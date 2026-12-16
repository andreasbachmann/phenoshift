from phenoshift.cache import load_cache, save_cache


def test_load_cache_missing_file_returns_empty_dict(tmp_path):
    assert load_cache(cache_file=tmp_path / "missing.json") == {}


def test_save_and_load_cache(tmp_path):
    test_file = tmp_path / "cache.json"
    save_cache(data={"2022,51.1,10.4": 9.6}, cache_file=test_file)
    assert load_cache(cache_file=test_file) == {"2022,51.1,10.4": 9.6}
