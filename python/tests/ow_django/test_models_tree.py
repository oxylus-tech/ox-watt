import pytest

from django.core.exceptions import ValidationError

from tests.django_project.testapp.models import TreeNode, FolderNode, FileNode


@pytest.fixture
def root_node(db):
    return TreeNode.objects.create(name="root")


@pytest.fixture
def second_root(db):
    return TreeNode.objects.create(name="second root")


@pytest.fixture
def child(root_node):
    return TreeNode.objects.create(name="child", parent=root_node)


@pytest.fixture
def child_2(root_node):
    return TreeNode.objects.create(name="child 2", parent=root_node)


@pytest.fixture
def subchild(child):
    return TreeNode.objects.create(name="subchild", parent=child)


@pytest.fixture
def all_nodes(root_node, second_root, child, child_2, subchild):
    return [root_node, second_root, child, child_2, subchild]


@pytest.fixture
def folder(db):
    return FolderNode.objects.create(name="folder")


@pytest.fixture
def second_folder(db):
    return FolderNode.objects.create(name="second folder")


@pytest.fixture
def subfolder(folder):
    return FolderNode.objects.create(name="subfolder", parent=folder)


@pytest.fixture
def file(folder):
    return FileNode.objects.create(name="file", folder=folder)


@pytest.fixture
def subfile(subfolder):
    return FileNode.objects.create(name="subfile", folder=subfolder)


class TestTreeNodeQuerySet:
    def test_root_nodes(self, all_nodes, root_node, second_root):
        assert set(TreeNode.objects.root_nodes()) == {
            root_node,
            second_root,
        }

    def test_find_clone(self, root_node, child):
        node = TreeNode(name=child.name, parent=root_node)

        assert list(TreeNode.objects.find_clone(node)) == [child]

    def test_find_clone_excludes_self(self, child):
        assert not TreeNode.objects.find_clone(child).exists()

    def test_find_clone_with_different_parent(
        self,
        second_root,
        child,
    ):
        node = TreeNode(name=child.name, parent=second_root)

        assert not TreeNode.objects.find_clone(node).exists()

    def test_children(self, root_node, child, child_2):
        assert set(TreeNode.objects.children(root_node)) == {
            child,
            child_2,
        }

    def test_descendants(self, root_node, child, child_2, subchild):
        assert list(TreeNode.objects.descendants(root_node)) == [
            child,
            child_2,
            subchild,
        ]

    def test_descendants_inclusive(self, root_node, child, child_2, subchild):
        assert list(TreeNode.objects.descendants(root_node, True)) == [
            root_node,
            child,
            child_2,
            subchild,
        ]

    def test_descendants_without_children(self, second_root):
        assert not TreeNode.objects.descendants(second_root).exists()

    def test_descendants_with_similar_path_prefix(self, root_node):
        node = TreeNode.objects.create(name="foo", parent=root_node)
        TreeNode.objects.create(name="foobar", parent=root_node)

        assert list(TreeNode.objects.descendants(node)) == []

    def test_ancestors_with_root_not_inclusive(self, root_node):
        assert not TreeNode.objects.ancestors(root_node, False).exists()

    def test_ancestors_with_root_inclusive(self, root_node):
        assert list(TreeNode.objects.ancestors(root_node, True)) == [
            root_node,
        ]

    def test_ancestors_not_inclusive(self, subchild, child, root_node):
        assert list(TreeNode.objects.ancestors(subchild)) == [
            root_node,
            child,
        ]

    def test_ancestors_inclusive(self, subchild, child, root_node):
        assert list(TreeNode.objects.ancestors(subchild, True)) == [
            root_node,
            child,
            subchild,
        ]

    def test_ancestors_with_duplicate_names(self, root_node, second_root):
        branch_a = TreeNode.objects.create(name="branch", parent=root_node)
        branch_b = TreeNode.objects.create(name="branch", parent=second_root)

        leaf_a = TreeNode.objects.create(name="leaf", parent=branch_a)
        leaf_b = TreeNode.objects.create(name="leaf", parent=branch_b)

        assert list(TreeNode.objects.ancestors(leaf_a)) == [
            root_node,
            branch_a,
        ]

        assert list(TreeNode.objects.ancestors(leaf_b)) == [
            second_root,
            branch_b,
        ]


class TestTreeNode:
    def test_on_save_with_parent(self, root_node, child):
        assert child.parent == root_node
        assert child.tree_id == root_node.tree_id
        assert child.level == 1
        assert child.path == f"{root_node.path}/{child.name}"

    def test_on_save_without_parent(self, root_node, second_root):
        assert root_node.tree_id == 1
        assert root_node.level == 0
        assert root_node.path == "/root"

        assert second_root.tree_id == 2
        assert second_root.level == 0
        assert second_root.path == "/second root"

    def test_on_save_update_paths(self, root_node, child, child_2, subchild):
        root_node.name = "new"
        root_node.save(update_fields=["name"])

        root_node.refresh_from_db()
        child.refresh_from_db()
        child_2.refresh_from_db()
        subchild.refresh_from_db()

        assert root_node.path == "/new"
        assert child.path == "/new/child"
        assert child_2.path == "/new/child 2"
        assert subchild.path == "/new/child/subchild"

    def test_validate_node(self, root_node, child):
        node = TreeNode(name=child.name, parent=root_node)

        with pytest.raises(ValidationError):
            node.validate_node()

    def test_move_to(self, second_root, child):
        child.move_to(second_root)
        child.refresh_from_db()

        assert child.parent == second_root
        assert child.tree_id == second_root.tree_id
        assert child.level == 1
        assert child.path == f"{second_root.path}/{child.name}"

    def test_move_to_updates_descendants(
        self,
        second_root,
        child,
        subchild,
    ):
        child.move_to(second_root)

        child.refresh_from_db()
        subchild.refresh_from_db()

        assert child.tree_id == second_root.tree_id
        assert child.level == 1
        assert child.path == "/second root/child"

        assert subchild.tree_id == second_root.tree_id
        assert subchild.level == 2
        assert subchild.path == "/second root/child/subchild"

    def test_move_to_root(self, root_node, second_root, child):
        child.move_to(None)
        child.refresh_from_db()

        assert child.tree_id == second_root.tree_id + 1
        assert child.parent is None
        assert child.level == 0
        assert child.path == "/child"

    def test_move_to_prevents_cycles(self, root_node, child, subchild):
        with pytest.raises(ValidationError):
            root_node.move_to(subchild)

    def test_move_to_without_save(self, root_node, second_root, child):
        old_tree_id = child.tree_id
        old_path = child.path

        child.move_to(second_root, save=False)

        assert child.parent == second_root
        assert child.tree_id == old_tree_id
        assert child.path == old_path

        child.refresh_from_db()

        assert child.parent == root_node
        assert child.tree_id == old_tree_id
        assert child.path == old_path

    def test_insert(self, second_root, child):
        second_root.insert(child)
        child.refresh_from_db()

        assert child.tree_id == second_root.tree_id
        assert child.parent == second_root

    def test_get_siblings(self, root_node, child, child_2):
        assert list(child.get_siblings()) == [child_2]

    def test_get_siblings_including_self(self, root_node, child, child_2):
        assert set(child.get_siblings(True)) == {child, child_2}

    def test_get_descendants(self, root_node, child, child_2, subchild):
        assert list(root_node.get_descendants()) == [
            child,
            child_2,
            subchild,
        ]

        assert list(root_node.get_descendants(True)) == [
            root_node,
            child,
            child_2,
            subchild,
        ]

        assert list(child.get_descendants()) == [subchild]
        assert list(child_2.get_descendants()) == []


class TestBaseTreeNode:
    def test_get_node_name(self, folder):
        assert folder.get_node_name() == "folder"

    def test_get_node_parent(self, folder, file):
        assert file.get_node_parent() == folder

    def test_get_node_parent_id(self, folder, file):
        assert file.get_node_parent_id() == folder.pk

    def test_get_node_path(self, folder, file):
        assert file.get_node_path() == "/folder/file"

    def test_path_updates_when_name_changes(self, folder):
        folder.name = "renamed"
        folder.save()

        folder.refresh_from_db()

        assert folder.path == "/renamed"


class TestTreeLeafQuerySet:
    def test_find_clone(self, folder, file):
        leaf = FileNode(name=file.name, folder=folder)

        assert list(FileNode.objects.find_clone(leaf)) == [file]

    def test_find_clone_excludes_self(self, file):
        assert not FileNode.objects.find_clone(file).exists()

    def test_find_clone_with_different_parent(
        self,
        folder,
        second_folder,
        file,
    ):
        leaf = FileNode(name=file.name, folder=second_folder)

        assert not FileNode.objects.find_clone(leaf).exists()


class TestTreeLeaf:
    def test_on_save(self, folder, file):
        assert file.folder == folder
        assert file.path == "/folder/file"

    def test_on_save_with_custom_parent_field(self, folder, file):
        assert file.get_node_parent() == folder
        assert file.get_node_parent_id() == folder.pk

    def test_update_name(self, folder, file):
        file.name = "renamed"
        file.save()

        file.refresh_from_db()

        assert file.path == "/folder/renamed"

    def test_validate_unique_node(self, folder, file):
        duplicate = FileNode(name=file.name, folder=folder)

        with pytest.raises(ValidationError):
            duplicate.validate_node()

    def test_folder_name_collision(self, subfolder):
        leaf = FileNode(name=subfolder.name, folder=subfolder.parent)

        with pytest.raises(ValidationError):
            leaf.validate_node()

    def test_leaf_name_collision(self, subfolder):
        FileNode.objects.create(name="other", folder=subfolder.parent)
        duplicate = FileNode(name="other", folder=subfolder.parent)

        with pytest.raises(ValidationError):
            duplicate.validate_node()


class TestTreeNodeLeafSynchronization:
    def test_update_folder_name(self, folder, file):
        folder.name = "renamed"
        folder.save()

        folder.refresh_from_db()
        file.refresh_from_db()

        assert folder.path == "/renamed"
        assert file.path == "/renamed/file"

    def test_move_folder_updates_files(
        self,
        folder,
        second_folder,
        file,
    ):
        folder.move_to(second_folder)

        folder.refresh_from_db()
        file.refresh_from_db()

        assert folder.path == "/second folder/folder"
        assert file.path == "/second folder/folder/file"

    def test_move_folder_updates_descendant_files(
        self,
        folder,
        second_folder,
        subfolder,
        subfile,
    ):
        folder.move_to(second_folder)

        folder.refresh_from_db()
        subfolder.refresh_from_db()
        subfile.refresh_from_db()

        assert folder.path == "/second folder/folder"
        assert subfolder.path == "/second folder/folder/subfolder"
        assert subfile.path == "/second folder/folder/subfolder/subfile"

    def test_move_folder_updates_tree_metadata(
        self,
        folder,
        second_folder,
        subfolder,
    ):
        folder.move_to(second_folder)

        folder.refresh_from_db()
        subfolder.refresh_from_db()

        assert folder.tree_id == second_folder.tree_id
        assert folder.level == 1

        assert subfolder.tree_id == second_folder.tree_id
        assert subfolder.level == 2
