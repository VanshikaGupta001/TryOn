"""Unit tests for node_id_map module."""

from node_id_map import NodeIDs


class TestNodeIDs:
    """Tests for the NodeIDs dataclass."""

    def test_default_instantiation(self):
        nodes = NodeIDs()
        assert nodes is not None

    def test_subject_image_loader_default(self):
        nodes = NodeIDs()
        assert nodes.subject_image_loader == "15"

    def test_clothes_image_loader_default(self):
        nodes = NodeIDs()
        assert nodes.clothes_image_loader == "14"

    def test_save_final_image_default(self):
        nodes = NodeIDs()
        assert nodes.save_final_image == "132"

    def test_k_sampler_advanced_default(self):
        nodes = NodeIDs()
        assert nodes.k_sampler_advanced == "30"

    def test_subject_clothes_segmenter_default(self):
        nodes = NodeIDs()
        assert nodes.subject_clothes_segmenter == "76"

    def test_all_fields_are_strings(self):
        nodes = NodeIDs()
        import dataclasses

        for field in dataclasses.fields(nodes):
            value = getattr(nodes, field.name)
            assert isinstance(value, str), f"{field.name} should be str, got {type(value)}"

    def test_all_ids_are_numeric_strings(self):
        nodes = NodeIDs()
        import dataclasses

        for field in dataclasses.fields(nodes):
            value = getattr(nodes, field.name)
            assert value.isdigit(), f"{field.name}='{value}' is not a numeric string"

    def test_no_duplicate_ids(self):
        nodes = NodeIDs()
        import dataclasses

        values = [getattr(nodes, f.name) for f in dataclasses.fields(nodes)]
        assert len(values) == len(set(values)), "Duplicate node IDs found"

    def test_custom_instantiation(self):
        nodes = NodeIDs(subject_image_loader="99", clothes_image_loader="100")
        assert nodes.subject_image_loader == "99"
        assert nodes.clothes_image_loader == "100"

    def test_unet_loader(self):
        nodes = NodeIDs()
        assert nodes.unet_loader == "2"

    def test_vae_loader(self):
        nodes = NodeIDs()
        assert nodes.vae_loader == "28"

    def test_vae_decode(self):
        nodes = NodeIDs()
        assert nodes.vae_decode == "31"

    def test_image_upscaler(self):
        nodes = NodeIDs()
        assert nodes.image_upscaler == "79"

    def test_yolo_cropper(self):
        nodes = NodeIDs()
        assert nodes.yolo_cropper == "123"
