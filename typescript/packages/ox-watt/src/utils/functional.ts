
/** Return true if input object is an iterable (exclude strings). **/
export function isIterable<TValue>(value: TValue): value is Extract<TValue, Iterable<unknown>> {
    return (
        typeof value !== "string"
        && typeof (value as {[Symbol.iterator]?: unknown})[Symbol.iterator] === "function"
    )
}

/**
 * Resolves and caches inherited static values.
 *
 * Object values are merged from parent to child, with child properties
 * overriding parent properties. Array values are concatenated from parent
 * to child.
 *
 * @typeParam T The type of the resolved values.
 * @param target Class constructor whose values are being resolved.
 * @param cacheKey Static property used to cache the resolved values.
 * @param parentGetter Method used to retrieve the parent's resolved values.
 * @param ownValues Values declared directly on the current class.
 * @returns The cached, resolved values.
 */
export function resolveStaticValues<T>(
    target: Record<string, any>,
    cacheKey: string,
    parentGetter: string | ((parent: any) => T[]),
    ownValues: T[] | undefined,
): T[];

/**
 * Resolves and caches inherited static values.
 *
 * Object values are merged from parent to child, with child properties
 * overriding parent properties.
 *
 * @typeParam T The type of the resolved values.
 * @param target Class constructor whose values are being resolved.
 * @param cacheKey Static property used to cache the resolved values.
 * @param parentGetter Method used to retrieve the parent's resolved values.
 * @param ownValues Values declared directly on the current class.
 * @returns The cached, resolved values.
 */
export function resolveStaticValues<T extends Record<string, unknown>>(
    target: Record<string, any>,
    cacheKey: string,
    parentGetter: string | ((parent: any) => T),
    ownValues: T | undefined,
): T;
/**
 * Resolves and caches inherited static values.
 *
 * Object values are merged from parent to child, with child properties
 * overriding parent properties. Array values are concatenated from parent
 * to child.
 *
 * @typeParam T The type of the resolved values.
 * @param target Class constructor whose values are being resolved.
 * @param cacheKey Static property used to cache the resolved values.
 * @param parentGetter Method used to retrieve the parent's resolved values.
 * @param ownValues Values declared directly on the current class.
 * @returns The cached, resolved values.
 */
export function resolveStaticValues<T extends Record<string, unknown> | unknown[]>(
    target: Record<string, any>,
    cacheKey: string,
    parentGetter: string | ((parent: any) => T),
    ownValues: T,
): T {
    if (!Object.prototype.hasOwnProperty.call(target, cacheKey)) {
        const parent = Object.getPrototypeOf(target);

        const inheritedValues = parent === Function.prototype
            ? (Array.isArray(ownValues) ? [] : {})
            : typeof parentGetter === "string"
                ? parent[parentGetter]()
                : parentGetter(parent);

        const resolvedValues = Array.isArray(ownValues)
            ? [...(inheritedValues ?? []), ...(ownValues ?? [])]
            : { ...(inheritedValues ?? {}), ...(ownValues  ?? {})};

        Object.defineProperty(target, cacheKey, {
            value: resolvedValues,
            writable: false,
            configurable: true,
        });
    }

    return target[cacheKey] as T;
}


/**
 * Return the first item of a path.
 *
 * @param path: path to split.
 * @param sep: stem separator.
 */
export function pathHead(path: string, sep: string = "."): [string,string|undefined] {
    const sepIndex = path.indexOf(sep);
    if(sepIndex == -1)
        return [path, undefined]
    return [
        path.substring(0, sepIndex),
        path.substring(sepIndex+1),
    ]
}

/**
 * Resolve path to a tree node child.
 *
 * @param path: path to the child.
 * @param node: the root node.
 * @param get: get child by name.
 * @param sep: path name's separator (default is ".")
 */
export function resolveTreePath<
    TNode,
>(
    root: TNode,
    path: string,
    get: (node: TNode, path: string) => TNode,
    sep: string = "."
): TNode | undefined {
    const [name, ...stems] = path.split(sep)
    if(!name)
        return undefined

    let item = get(root, name);
    for(const stem of stems) {
        if(!item)
            return undefined
        item = get(item, stem)
    }
    return item
}



/**
 * Cache the result of a getter on the object or class that accesses it.
 *
 * The first access evaluates the original getter and replaces it with
 * a non-writable own property. Subsequent accesses return the cached value.
 *
 * Supports both instance and static getters.
 *
 * @param getter - Original getter implementation.
 * @param context - Getter decorator context.
 * @returns A replacement getter that caches its result.
 *
 * @example
 *
 * // Using TypeScript decorator
 *
 * class MyModel {
 *    static entity = "users.User"
 *
 *    @cached
 *    def get $app(): string | undefined {
 *        return this.entity.includes(".") ? this.entity.split(".", 2)[0] : undefined
 *    }
 * }
 */
export function cachedProperty<This extends object, Value>(
    getter: (this: This) => Value,
    context: ClassGetterDecoratorContext<This, Value>
): (this: This) => Value {
    return function (this: This): Value {
        const value = getter.call(this)

        Object.defineProperty(this, context.name, {
            value,
            writable: false,
            configurable: true
        })

        return value
    }
}
