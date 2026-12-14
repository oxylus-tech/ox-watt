import { t } from "../i18n"
import { cachedProperty } from "../utils/functional"

/**
 * The class interface of an entity.
 */
export interface EntityClass {
    /** The entity type shared among multiple subclasses. **/
    readonly entityType: string;
    /** The entity identifier specific to each subclasses **/
    readonly entity: string;
    /** Application name (depends on the entity) **/
    readonly $app: string;
    /** Entity object name. **/
    readonly $name: string;
}

/**
 * Base class providing a static entity matching backend's one.
 *
 * The static attribute `entity` is provided by sub-classes, whilst the
 * entity `name` and `app` are properties extracted from it.
 *
 * This class also add utility methods for translation.
 */
export class Entity {
    /**
     * The type of an entity shared among multiple subclasses.
     *
     * It allows to build up i18n keys' prefixes.
     */
    static readonly entityType: string;

    /**
     * The entity identifier provided by subclasses.
     *
     * It shall have a format as: `app.object`.
     *
     * For a Django model, it shall reflect the value of `Model._meta.label_lower`.
     */
    static readonly entity: string;

    /**
     * The name used to register this model class.
     * It should match to corresponding backend's model if any.
     */
    @cachedProperty
    static get $name(): string {
        return this.entity.includes(".")
                ? this.entity.split(".", 2)[1]
                : this.entity
    }

    /** Application name owning the model class. */
    @cachedProperty
    static get $app(): string|undefined {
        return this.entity.includes(".")
                ? this.entity.split(".", 2)[0]
                : undefined
    }

    /** The class i18n prefix. **/
    @cachedProperty
    static get $i18nPrefix(): string {
        return this.$app
            ? `${this.$app}.${this.entityType}.${this.$name}`
            : `${this.entityType}.${this.$name}`
    }

    /**
     * Return the key used in i18n.
     *
     * @param key: optional sub-element key.
     */
    static i18nKey(key?: string): string {
        return key ? this.$i18nPrefix + "." + key : this.$i18nPrefix
    }

    /**
     * Return a translation related to this class.
     *
     * It uses {@link Entity.i18nKey} to get the actual key, and calls
     * the `t` function on it using provided parameters.
     *
     * @param key: option sub-element key.
     * @param args: argument passed down to `t`.
     */
    static i18n(key?: string, ...args: unknown[]): string {
        return Reflect.apply(t, this, [this.i18nKey(key), ...args]) as string
    }
}
