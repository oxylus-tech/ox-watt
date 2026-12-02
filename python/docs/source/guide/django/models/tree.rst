.. _guide-django-tree:

Trees
=====

.. automodule:: ox_watt.django.models.tree


Example
-------

.. code-block:: python

    class MyNode(TreeNode):
        # leaves_field designate we have a related TreeLeaf model.
        _node_config = TreeNodeConfig(leaves_field="leaves")

    class MyLeaf(TreeLeaf):
        parent = models.ForeignKey(MyNode, models.CASCADE, related_name="leaves")


    # Create nodes...
    root_node = MyNode.objects.create(name="root")
    other_root_node = MyNode.objects.create(name="second-root")

    child_1 = MyModel.objects.create(name="child-1", parent=root_node)
    child_2 = MyModel.objects.create(name="child-2", parent=root_node)

    # Operations
    child_2.move_to(child_1)
    root_node.insert(child_2)

    # Get relatives...
    child_1.get_siblings()      # sibling nodes
    child_1.get_children()      # direct descendants
    child_1.get_descendants()   # all descendants
    child_1.get_descendants(inclusive=True)   # all descendants including self
    child_2.get_ancestors()     # all ancestors
    child_2.get_ancestors(inclusive=True)     # all ancestors including self

You can use :py:attr:`BaseTreeNode.tree_id` to assign nodes and leaves to particular
tree. This allows for example to have multiple node with the same path:

.. code-block:: python

    # We use this class to avoid race condition on id acquisition.
    # But you're not constraint to use it.
    from ox_watt.django.models import ModelIdCounter

    tree_id_1 = ModelIdCounter.objects.acquire(MyNode)
    tree_id_2 = ModelIdCounter.objects.acquire(MyNode)

    root_1 = MyNode.objects.create(name="root", tree_id=tree_id_1)
    root_2 = MyNode.objects.create(name="root", tree_id=tree_id_2)

.. note::

    Tree id is propagated to children, and taken from the parent on insert/move.
    However this is still up to you to manage tree_id acquisition and cross-trees
    operations.

Custom related fields:

.. code-block:: python

    class MyFolder(TreeNode):
        folder = models.ForeignKey(MyFolder, models.CASCADE, related_name="files")

        _node_config = TreeNodeConfig(leaves_field="files")

        # Clear up parent model field
        # You can do the same for name if you want to change it
        parent = None


    class MyFile(TreeLeaf):
        folder = models.ForeignKey(MyFolder, models.CASCADE, related_name="files")

        _node_config = TreeLeafConfig(parent_field="folder")
        parent = None


Configuration
-------------

You can configure the data model and some behaviors using :py:class:`TreeNodeConfig`
and :py:class:`TreeLeafConfig` on the concrete models.


Concurrency
-----------

Since it can be really complex to handle concurrency with trees, you can use
a global lock as the following:

.. code-block:: python

    from django.db import transaction
    from ox_watt.django.models import IntLock

    # ...
    # my_node = ...

    with transaction.atomic():
        IntLock.objects.acquire(MyNode, my_node.tree_id)
        # Perform tree operation

        # If you're doing cross-trees operation, you'll have to lock
        # the other tree's id.
