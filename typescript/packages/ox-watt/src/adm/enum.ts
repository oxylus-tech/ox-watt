import { t } from '../i18n'
import { Entity } from './entity'


/**
 * Supported enum member values.
 */
export type EnumValue = string | number

/**
 * Enum member definitions.
 */
export type EnumDefinition = Record<string, EnumValue>

/**
 * An item suitable for selection components.
 *
 * @typeParam TValue - Enum member value type.
 */
export interface EnumItem<TValue extends EnumValue = EnumValue> {
    /** Enum member name. */
    key: string

    /** Enum member value. */
    value: TValue

    /** Translated member label. */
    title: string
}

/**
 * Extract enum member names from a definition.
 *
 * @typeParam T - Enum definition.
 */
export type EnumKeys<T extends EnumDefinition> = keyof T & string

/**
 * Extract enum member values from a definition.
 *
 * @typeParam T - Enum definition.
 */
export type EnumValues<T extends EnumDefinition> = T[keyof T]

/**
 * Extract enum member entries from a definition.
 *
 * @typeParam T - Enum definition.
 */
export type EnumEntries<T extends EnumDefinition> = [
    keyof T,
    T[keyof T],
][]

/**
 * Generated enum class.
 *
 * @typeParam T - Enum member definitions.
 * @typeParam TEntity - Entity identifier.
 * @typeParam TStatic - Additional static properties.
 */
export type EnumClass<
    T extends EnumDefinition,
    TEntity extends string = string,
    TStatic extends object = {},
> = typeof Enum
    & Readonly<T>
    & TStatic
    & {
        readonly entity: TEntity
        readonly members: Readonly<T>
    }

/**
 * Base class for ADM enumerations.
 *
 * Enum definitions are generated using Enum.create().
 * Members are declared as uppercase properties and exposed as static members.
 *
 * @example
 *
 * const Status = Enum.create('app.status', {
 *     ACTIVE: 'active',
 *     INACTIVE: 'inactive',
 *     PENDING: 'pending',
 * })
 *
 * Status.ACTIVE
 * Status.members
 * Status.values
 * Status.label(Status.ACTIVE)
 */
export abstract class Enum extends Entity {
    /** Enum member definitions. */
    declare static readonly members: Readonly<EnumDefinition>

    /**
     * Prevent enum instantiation.
     */
    protected constructor() {
        super()
        throw new TypeError('Enum definitions cannot be instantiated')
    }

    /**
     * Return enum member names.
     *
     * @returns Enum member names.
     */
    static get keys(): string[] {
        return Object.keys(this.members)
    }

    /**
     * Return enum member values.
     *
     * @returns Enum member values.
     */
    static get values(): EnumValue[] {
        return Object.values(this.members)
    }

    /**
     * Return enum member entries.
     *
     * @returns Enum member name/value pairs.
     */
    static get entries(): [string, EnumValue][] {
        return Object.entries(this.members)
    }

    /**
     * Returns the translated label of the enum or one of its members.
     *
     * @param prop - The member key or value to translate.
     * @returns The translated label.
     */
    static toString(prop?: string | number): string {
        return this.label(prop)
    }

    /**
     * Translate an enum or one of its members.
     *
     * Translation keys follow the structure:
     * - `{entity}` for the enum label.
     * - `{entity}.{member}` for a member label.
     * - `{entity}._.{member}` as a fallback member label.
     *
     * @param prop - Optional enum member name or value.
     * @returns Translated enum or member label.
     */
    static label(prop?: string | number): string {
        if (prop === undefined)
            return t(this.entity)

        const entry = this.entries.find(
            ([key, value]) => key === prop || value === prop,
        )

        if (!entry)
            return String(prop)

        const [key, value] = entry

        for (const candidate of [key, value]) {
            const name = String(candidate)
            const direct = `${this.entity}.${name}`
            const translated = t(direct)

            if (translated !== direct)
                return translated

            const fallback = `${this.entity}._.${name}`
            const fallbackTranslated = t(fallback)

            if (fallbackTranslated !== fallback)
                return fallbackTranslated
        }

        return key
            .replaceAll('_', ' ')
            .replace(/^./, char => char.toUpperCase())
    }

    /**
     * Return translated enum items suitable for selection components.
     *
     * @returns Translated enum items.
     */
    static get items(): EnumItem[] {
        return this.entries.map(([key, value]) => ({
            key,
            value,
            title: this.label(key),
        }))
    }

    /**
     * Creates an enum definition from this base class.
     *
     * @param entity - The entity identifier of the enum.
     * @param definition - The enum member definitions.
     * @param extensions - Optional additional static properties.
     * @returns The generated enum definition class.
     * @throws TypeError if this class or one of its ancestors already
     * defines enum members.
     */
    static create<
        const T extends EnumDefinition,
        TEntity extends string,
        TStatic extends object = {},
    >(
        entity: TEntity,
        definition: T & {
            readonly [K in keyof T]:
                K extends string
                    ? K extends Uppercase<K>
                        ? T[K]
                        : never
                    : never
        },
        extensions?: TStatic,
    ): EnumClass<T, TEntity, TStatic> {
        if (hasEnumMembers(this)) {
            throw new TypeError(
                'Cannot create an enum definition from another enum definition',
            )
        }

        return buildEnum(
            this,
            entity,
            definition,
            extensions,
        )
    }

    /**
     * Creates a copy of this enum definition with a different entity.
     *
     * The generated class inherits from the current enum class, preserving
     * its static behavior and extensions.
     *
     * @param entity - The entity identifier of the cloned enum.
     * @returns The cloned enum definition class.
     */
    static clone<
        const TEntity extends string,
        T extends EnumDefinition,
        TStatic extends object = {},
    >(
        this: EnumClass<T, string, TStatic>,
        entity: TEntity,
    ): EnumClass<T, TEntity, TStatic> {
        return buildEnum(
            this,
            entity,
            this.members,
        )
    }

}




/**
 * Creates an enum definition class.
 *
 * The generated class inherits from the supplied base class, allowing
 * specialized enum classes and cloned definitions to preserve their
 * inherited static behavior.
 *
 * @param base - The class to extend.
 * @param entity - The entity identifier of the generated enum.
 * @param members - The enum member definitions.
 * @param extensions - Optional additional static properties.
 * @returns The generated enum definition class.
 */
function buildEnum<
    const T extends EnumDefinition,
    TEntity extends string,
    TStatic extends object = {},
>(
    base: typeof Enum,
    entity: TEntity,
    members: T,
    extensions?: TStatic,
): EnumClass<T, TEntity, TStatic> {
    class GeneratedEnum extends base {}

    const definitions = Object.freeze({ ...members })

    const descriptors = Object.fromEntries(
        Object.entries(definitions).map(([key, value]) => [
            key,
            {
                value,
                enumerable: true,
                configurable: false,
                writable: false,
            },
        ]),
    )

    Object.defineProperties(GeneratedEnum, {
        entity: {
            value: entity,
            enumerable: true,
            configurable: false,
            writable: false,
        },
        members: {
            value: definitions,
            enumerable: true,
            configurable: false,
            writable: false,
        },
        ...descriptors,
    })

    if (extensions) {
        Object.defineProperties(
            GeneratedEnum,
            Object.getOwnPropertyDescriptors(extensions),
        )
    }

    return GeneratedEnum as unknown as EnumClass<
        T,
        TEntity,
        TStatic
    >
}


/**
 * Checks whether a class or one of its ancestors defines enum members.
 *
 * @param cls - The enum class to inspect.
 * @returns Whether the class hierarchy contains enum members.
 */
function hasEnumMembers(cls: typeof Enum): boolean {
    let current: object | null = cls

    while (current && current !== Enum) {
        const descriptor = Object.getOwnPropertyDescriptor(
            current,
            'members',
        )

        if (descriptor) {
            const members = descriptor.value as
                | EnumDefinition
                | undefined

            if (members && Object.keys(members).length > 0) {
                return true
            }
        }

        current = Object.getPrototypeOf(current)
    }

    return false
}
