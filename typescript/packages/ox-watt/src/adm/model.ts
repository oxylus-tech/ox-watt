import type { ShallowRef } from 'vue'
import { cloneDeep } from 'lodash-es';

import { t } from '../i18n';
import { ReactiveKeyedStore, type StoreGetOptions } from '../utils';

import type { SerializerField, RelationDefinitions } from './model.types';
import { Spec, type SpecClass, type SpecValidationOptions } from './spec';


export type ModelId = unknown;


/**
 * Defines the static contract shared by all model classes.
 */
export interface ModelClass<TModel extends Model = Model> extends SpecClass<ModelValidationOptions> {
    /** The fields declared by this model class. */
    fields: Record<string, SerializerField>;

    /** The unique name used to register this model. */
    modelName: string;

    /** The attribute name used as model id. */
    idField: string;

    /** The relations definitions. */
    relations: TModel["relations"]

    entity: string;

    /**
     * Constructs an instance from already processed data.
     * @param data The values assigned to the instance.
     */
    new (data?: Record<string, unknown>): TModel;

    deserialize<T extends typeof Model>(input: unknown, options?: ModelDeserializeOptions): InstanceType<T>;

    i18nKey(key?: string): string;
    i18n(key: string, ...args: unknown[]): string;
    label(field?: string): string;
    labelPlural(field?: string): string;
    getRelations(): RelationDefinitions;
    getRelation(name: string): RelationDefinitions[string] | undefined;
}

/** Model of a model class. **/
export type ModelOf<TModelClass extends ModelClass> = InstanceType<TModelClass>;

/** Model store for the provided model class. **/
export type ModelStoreOf<TModelClass extends ModelClass> = ModelStore<ModelOf<TModelClass>>;
/** ShallowRef using a model class. **/
export type ModelRefOf<TModelClass extends ModelClass> = ShallowRef<ModelOf<TModelClass>>;
/** The entity of a model class. **/
export type ModelEntity<TModelClass extends ModelClass> = TModelClass["entity"];


/**
 * Serialization options for a model instance.
 */
export interface ModelSerializeOptions {
    /** Optional list of field names to serialize. */
    fields?: string[];
}

/**
 * Options for model deserialization.
 */
export interface ModelDeserializeOptions {
    /** Allow partial deserialization. **/
    partial?: boolean;

    /** Do not throw error on deserialization error **/
    noExc?: boolean

    /**
     * Save item into the model store.
     *
     * This is at handled at the repository level.
     */
    save?: boolean;
}

/**
 * Options controlling model validation.
 */
export interface ModelValidationOptions extends SpecValidationOptions {}


/**
 * Defines the structure and behavior of model instances.
 */
export class Model extends Spec {
    [key: string]: unknown;

    /** The fields declared by this model class. */
    static fields: Record<string, SerializerField> = {};

    /** The relations on this model class. */
    static relations: RelationDefinitions = {};

    /** Cached resolved relations for this model class. */
    private static _resolvedRelations?: RelationDefinitions;

    /**
     * Model unique entity identifier.
     *
     * It shall be understandable by the backend as eg. Django's models
     * `lower_label`.
     *
     * It is also used to target models using relations.
     */
    static readonly entity: string

    /** Attribute name used as model id. */
    static readonly idField = 'id';

    /**
     * Creates an instance by assigning its supplied data without validation.
     * @param data The values to assign to the instance.
     */
    constructor(data: Record<string, unknown> = {}) {
        super();
        Object.assign(this, data);
    }

    /**
     * The name used to register this model class.
     * It should match to corresponding backend's model if any.
     */
    static get modelName(): string {
        const value = this.entity.includes(".")
                ? this.entity.split(".", 2)[1]
                : this.entity
        Object.defineProperty(this, "modelName", {value, writable: false, configurable: true})
        return value
    }

    /** Application name owning the model class. */
    static get app(): string|undefined {
        const value = this.entity.includes(".")
                ? this.entity.split(".", 2)[0]
                : undefined
        Object.defineProperty(this, "app", {value, writable: false, configurable: true})
        return value
    }

    /** Return the instance's id as configured by the model (`idField`) */
    get $id(): ModelId {
        return this[(this.constructor as typeof Model).idField]
    }

    /**
     * Return the key used in i18n.
     *
     * @param key: optional sub element key.
     */
    static i18nKey(key?: string): string {
        let prefix = this.app ? `${this.app}.models.${this.modelName}` : `models.${this.modelName}`
        if(key)
            return prefix + "." + key
        return prefix
    }

    /**
     * Return a translation for this model.
     */
    static i18n(key?: string, ...args: unknown[]): string {
        return Reflect.apply(t, this, [this.i18nKey(key), ...args]) as string
    }

    /** Return the model's (or one of its fields) translated label.
    */
    static label(field?: string): string {
        const key = field && `fields.${field}`
        return this.i18n(key)
    }

    /** Same as `label`, but in plural form. */
    static labelPlural(field?: string): string {
        const key = field && `fields.${field}`
        return this.i18n(key, 2)
    }

    /**
     * Returns all relations declared by this model and its ancestors.
     *
     * Child declarations override inherited relations with the same name.
     * The result is cached independently for each model class.
     *
     * @returns The resolved relation definitions.
     */
    static getRelations(): RelationDefinitions {
        if (!Object.prototype.hasOwnProperty.call(this, '_resolvedRelations')) {
            const parent = Object.getPrototypeOf(this) as typeof Model;

            Object.defineProperty(this, '_resolvedRelations', {
                value: {
                    ...(parent !== Model ? parent.getRelations() : {}),
                    ...this.relations,
                },
                writable: true,
                configurable: true,
            });
        }

        return this._resolvedRelations!;
    }

    /**
     * Returns a relation declared by this model or one of its ancestors.
     *
     * @param name Relation name.
     * @returns The relation definition, or undefined if it does not exist.
     */
    static getRelation(name: string): RelationDefinitions[string] | undefined {
        return this.getRelations()[name];
    }

    // FIXME: move this into Spec.
    /**
     * Deserializes and validates model data.
     *
     * @param input Raw model data.
     * @param options Deserialization options.
     * @returns A new model instance.
     */
    static deserialize<T extends typeof Model>(
        input: unknown,
        options?: ModelDeserializeOptions,
    ): InstanceType<T> {
        if (typeof input !== 'object' || input === null || Array.isArray(input)) {
            throw new TypeError(
                `Expected an object to deserialize "${this.modelName}".`,
            );
        }

        const source = input as Record<string, unknown>;
        const data: Record<string, unknown> = {};

        for (const [name, field] of Object.entries(this.getFields())) {
            if (field.readOnly || !(name in source)) {
                continue;
            }

            data[name] = field.deserialize(source[name], {
                modelOptions: options ?? {},
            });
        }

        this.validate(data, { partial: options?.partial });

        return new this(data) as InstanceType<T>;
    }

    /**
     * Creates an independent copy of the model's declared fields.
     *
     * @returns A copied model instance.
     */
    copy(): this {
        const copy = Object.create(Object.getPrototypeOf(this));
        const fields = (this.constructor as typeof Model).getFields()
        for (const name of Object.keys(fields))
            copy[name] = cloneDeep(this[name]);
        return copy;
    }

    /**
     * Serializes this model instance.
     *
     * @param options Serialization options or a list of field names.
     * @returns The serialized model data.
     */
    serialize(
        options: ModelSerializeOptions | string[] = {},
    ): Record<string, unknown> {
        const modelClass = this.constructor as typeof Model;
        const normalized: ModelSerializeOptions = Array.isArray(options)
            ? { fields: options ?? undefined }
            : options;

        const fields = modelClass.getFields()
        const names = normalized.fields ?? Object.keys(modelClass.fields);
        const data: Record<string, unknown> = {};

        for (const name of names) {
            const field = fields[name];

            if (!field || field.writeOnly || !(name in this)) {
                continue;
            }

            data[name] = field.serialize(
                (this as Record<string, unknown>)[name],
                {
                    modelOptions: normalized,
                },
            );
        }

        return data;
    }
}


/**
 * Get options for the ModelStore.
 */

export interface ModelStoreGetOptions extends StoreGetOptions {
}


/**
 * In-memory storage for a single model type.
 *
 * One ModelStore instance is intended to be owned by one Repository.
 */
export class ModelStore<
        TModel extends Model,
        TGetOptions extends ModelStoreGetOptions = ModelStoreGetOptions,
    >
    extends ReactiveKeyedStore<ModelId, TModel, TGetOptions>
{
    static override keyField = "$id"

    constructor(
        readonly model: ModelClass<TModel>,
        items?: Map<ModelId, TModel>|Iterable<TModel>|null,
    ){
        super(items)
    }
}
