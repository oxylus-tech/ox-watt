/**
 * Provides common descriptive properties for a named descriptor.
 */
export interface DescriptorBase {
    name: string;
    title?: string;
    description?: string;
    icon?: string;
}

/**
 * Provides common descriptive properties for a named descriptor with an optional title.
 */
export interface Descriptor extends Omit<DescriptorBase, 'title'> {
    title?: string;
}



export interface GroupDescriptorBase<TItem>
    extends DescriptorBase
{
    items: TItem[];
}


/**
 * Represents a descriptor containing items.
 *
 * The item type determines whether the group is a simple container or
 * supports nested groups.
 *
 * Examples:
 *
 * Simple container:
 * ```ts
 * interface Action extends Descriptor {
 *     execute: () => void;
 * }
 *
 * interface ActionGroup extends GroupDescriptor<Action, false> {}
 * ```
 *
 * Tree of named definitions:
 * ```ts
 * interface DescriptorTreeItem
 *     extends Descriptor<false> {}
 *
 * interface DescriptorTree
 *     extends GroupDescriptor<
 *         DescriptorTreeItem | DescriptorTree,
 *         false
 *     > {}
 * ```
 *
 * Container of arbitrary objects:
 * ```ts
 * interface ProductGroup extends GroupDescriptor<Product, false> {}
 * ```
 *
 * @template TItem - The type of items contained in the group.
 * @template TRequiredTitle - Whether the title is required.
 */
export interface GroupDescriptor<TItem>
    extends Descriptor
{
    items: TItem[];
}


/**
 * Checks whether a definition is a named group.
 *
 * @param definition - The definition to inspect.
 * @returns Whether the definition contains an items array.
 */
export function isGroupDescriptor<TItem>(
    definition: Descriptor | GroupDescriptor<TItem>,
): definition is GroupDescriptor<TItem> {
    return 'items' in definition && Array.isArray(definition.items);
}
