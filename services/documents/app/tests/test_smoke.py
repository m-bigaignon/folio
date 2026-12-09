import documents


def test_package_is_importable() -> None:
    assert documents.__name__ == "documents"
