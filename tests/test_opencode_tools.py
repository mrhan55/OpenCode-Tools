#!/usr/bin/env python3
"""Test suite opencode-tools (stdlib only).

Jalankan:  python3 tests/test_opencode_tools.py
"""
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "opencode-tools.py")

V1_CFG = {
    "$schema": "https://opencode.ai/config.json",
    "provider": {
        "alpha": {
            "npm": "@ai-sdk/openai-compatible",
            "name": "Alpha",
            "options": {"baseURL": "https://alpha.example.com/v1", "apiKey": "sk-alpha-123456"},
            "models": {"m1": {"name": "m1"}, "m2": {"name": "m2"}},
        },
        "beta": {
            "npm": "@ai-sdk/openai-compatible",
            "name": "Beta",
            "options": {"baseURL": "http://10.0.0.5:8080/v1", "apiKey": ""},
            "models": {},
        },
    },
}

V2_CFG = {
    "$schema": "https://opencode.ai/config.json",
    "providers": {
        "gamma": {
            "name": "Gamma",
            "settings": {"baseURL": "https://gamma.example.com/v1", "apiKey": "sk-gamma"},
            "models": {"g1": {}},
        }
    },
}


def load_module(tmp):
    spec = importlib.util.spec_from_file_location("oct_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cfg_dir = os.path.join(tmp, ".config", "opencode")
    os.makedirs(cfg_dir, exist_ok=True)
    mod.HOME = tmp
    mod.CFG = os.path.join(cfg_dir, "opencode.json")
    mod.SFILE = os.path.join(cfg_dir, ".sync_settings.json")
    mod.APATHS = os.path.join(cfg_dir, ".agents_paths.json")
    mod.LOGF = os.path.join(cfg_dir, "opencode-tools.log")
    return mod


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="oct-test-")
        self.ht = load_module(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_cfg(self, data):
        with open(self.ht.CFG, "w") as f:
            json.dump(data, f, indent=2)


class TestSchemaDetection(Base):
    def test_v1_detected(self):
        self.assertEqual(self.ht.schema_keys(V1_CFG), ("provider", "options", "V1"))

    def test_v2_detected(self):
        self.assertEqual(self.ht.schema_keys(V2_CFG), ("providers", "settings", "V2"))

    def test_empty_defaults_to_v1_without_cli(self):
        # opencode tidak terpasang di lingkungan uji -> default V1
        self.assertEqual(self.ht.schema_keys({}), ("provider", "options", "V1"))


class TestConfigIO(Base):
    def test_load_missing_creates_skeleton(self):
        cfg = self.ht.load_cfg()
        self.assertIn("$schema", cfg)
        rk, _, _ = self.ht.schema_keys(cfg)
        self.assertIn(rk, cfg)

    def test_load_invalid_json_raises(self):
        with open(self.ht.CFG, "w") as f:
            f.write("{bukan json")
        with self.assertRaises(Exception):
            self.ht.load_cfg()

    def test_load_non_dict_raises(self):
        with open(self.ht.CFG, "w") as f:
            json.dump(["a", "b"], f)
        with self.assertRaises(ValueError):
            self.ht.load_cfg()

    def test_save_roundtrip(self):
        self.write_cfg(V1_CFG)
        cfg = self.ht.load_cfg()
        self.ht.save_cfg(cfg)
        with open(self.ht.CFG) as f:
            back = json.load(f)
        self.assertEqual(back, V1_CFG)

    def test_save_creates_backup(self):
        self.write_cfg(V1_CFG)
        cfg = self.ht.load_cfg()
        self.ht.save_cfg(cfg)
        self.assertTrue(os.path.exists(self.ht.CFG + ".bak"))

    def test_save_is_atomic_no_tmp_left(self):
        self.write_cfg(V1_CFG)
        self.ht.save_cfg(self.ht.load_cfg())
        self.assertFalse(os.path.exists(self.ht.CFG + ".tmp"))


class TestSettings(Base):
    def test_default_timeout(self):
        self.assertEqual(self.ht.get_timeout(), 60)

    def test_timeout_set_and_floor(self):
        st = self.ht.load_settings()
        st["timeout"] = 90
        self.ht.save_settings(st)
        self.assertEqual(self.ht.get_timeout(), 90)

    def test_timeout_bad_value_falls_back(self):
        st = self.ht.load_settings()
        st["timeout"] = "abc"
        self.ht.save_settings(st)
        self.assertEqual(self.ht.get_timeout(), 60)

    def test_pmode_default(self):
        self.assertEqual(self.ht.get_pmode("x"), {"mode": "auto", "selected": []})

    def test_pmode_set_get_del(self):
        self.ht.set_pmode("alpha", "custom", ["m1"])
        self.assertEqual(self.ht.get_pmode("alpha")["selected"], ["m1"])
        self.ht.del_pmode("alpha")
        self.assertEqual(self.ht.get_pmode("alpha")["mode"], "auto")

    def test_pmode_corrupt_shapes_are_safe(self):
        st = {"timeout": 30, "modes": {"a": "bukan-dict"}}
        self.ht.save_settings(st)
        self.assertEqual(self.ht.get_pmode("a"), {"mode": "auto", "selected": []})


class TestParsing(Base):
    def test_parse_range(self):
        ids = ["a", "b", "c", "d", "e"]
        self.assertEqual(self.ht.parse_range("1,3", ids), ["a", "c"])
        self.assertEqual(self.ht.parse_range("2-4", ids), ["b", "c", "d"])
        self.assertEqual(self.ht.parse_range("all", ids), ids)
        self.assertEqual(self.ht.parse_range("99", ids), [])
        self.assertEqual(self.ht.parse_range("x", ids), [])
        self.assertEqual(self.ht.parse_range("", ids), [])

    def test_parse_range_reversed_bounds(self):
        ids = ["a", "b", "c"]
        self.assertEqual(self.ht.parse_range("3-1", ids), ["a", "b", "c"])

    def test_mask_hides_secret(self):
        self.assertEqual(self.ht.mask(""), "-")
        masked = self.ht.mask("sk-123456789abcdef")
        self.assertNotIn("123456789", masked)
        self.assertIn("***", masked)

    def test_is_back(self):
        for v in ("0", "back", "BACK", " b ", ""):
            self.assertTrue(self.ht.is_back(v), v)
        self.assertFalse(self.ht.is_back("1"))


class TestProviderOps(Base):
    def test_list_returns_keys(self):
        self.write_cfg(V1_CFG)
        keys = self.ht.list_p(self.ht.load_cfg())
        self.assertEqual(keys, ["alpha", "beta"])

    def test_list_empty(self):
        self.assertEqual(self.ht.list_p(self.ht.load_cfg()), [])

    def test_fetch_models_parses_openai_shape(self):
        # uji parser tanpa network dengan memalsukan urlopen
        import io
        payload = json.dumps({"data": [{"id": "a"}, {"id": "b"}, {"noid": 1}]}).encode()

        class FakeResp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        orig = self.ht.urllib.request.urlopen
        self.ht.urllib.request.urlopen = lambda *a, **k: FakeResp(payload)
        try:
            got = self.ht.fetch_models("https://x.example.com/v1", "k")
        finally:
            self.ht.urllib.request.urlopen = orig
        self.assertEqual(sorted(got), ["a", "b"])

    def test_fetch_models_accepts_bare_list(self):
        import io
        payload = json.dumps(["x", "y"]).encode()

        class FakeResp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        orig = self.ht.urllib.request.urlopen
        self.ht.urllib.request.urlopen = lambda *a, **k: FakeResp(payload)
        try:
            got = self.ht.fetch_models("https://x.example.com/v1", "k")
        finally:
            self.ht.urllib.request.urlopen = orig
        self.assertEqual(sorted(got), ["x", "y"])


class TestV2Support(Base):
    def test_list_v2(self):
        self.write_cfg(V2_CFG)
        self.assertEqual(self.ht.list_p(self.ht.load_cfg()), ["gamma"])

    def test_sync_uses_settings_key_and_models_key(self):
        self.write_cfg(V2_CFG)
        cfg = self.ht.load_cfg()
        rk, ok, _ = self.ht.schema_keys(cfg)
        self.assertEqual(rk, "providers")
        self.assertEqual(ok, "settings")
        p = cfg[rk]["gamma"]
        self.assertIn("baseURL", p[ok])

    def test_v2_save_roundtrip(self):
        self.write_cfg(V2_CFG)
        cfg = self.ht.load_cfg()
        self.ht.save_cfg(cfg)
        with open(self.ht.CFG) as f:
            back = json.load(f)
        self.assertEqual(back, V2_CFG)


class TestAgents(Base):
    def test_agents_init_creates_file(self):
        path = os.path.join(self.tmp, "AGENTS.md")
        self.ht.pick_new_agents = lambda: path
        self.ht.input = None
        import builtins
        orig = builtins.input
        builtins.input = lambda *a, **k: "y"
        try:
            self.ht.agents_init()
        finally:
            builtins.input = orig
        self.assertTrue(os.path.exists(path))
        with open(path) as f:
            self.assertIn("# AGENTS.md", f.read())

    def test_find_agents_includes_created(self):
        path = os.path.join(self.tmp, "AGENTS.md")
        with open(path, "w") as f:
            f.write("# x")
        self.ht.save_apath(path)
        self.assertIn(path, self.ht.find_agents())

    def test_save_apath_no_duplicates(self):
        p = os.path.join(self.tmp, "AGENTS.md")
        self.ht.save_apath(p)
        self.ht.save_apath(p)
        with open(self.ht.APATHS) as f:
            self.assertEqual(json.load(f).count(p), 1)


class TestScreenControl(unittest.TestCase):
    """clear_screen harus aman di non-tty dan bisa dinonaktifkan lewat env."""

    def _load(self):
        spec = importlib.util.spec_from_file_location("oct_screen", SCRIPT)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_no_output_when_not_tty(self):
        import io
        mod = self._load()
        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            mod.clear_screen()
        finally:
            sys.stdout = old
        self.assertEqual(buf.getvalue(), "", "non-tty tidak boleh menulis escape")

    def test_disabled_by_env(self):
        import io
        mod = self._load()
        os.environ["OPENCODE_TOOLS_NO_CLEAR"] = "1"
        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            mod.clear_screen()
        finally:
            sys.stdout = old
            del os.environ["OPENCODE_TOOLS_NO_CLEAR"]
        self.assertEqual(buf.getvalue(), "")

    def test_pause_survives_eof(self):
        import builtins
        mod = self._load()
        orig = builtins.input
        builtins.input = lambda *a, **k: (_ for _ in ()).throw(EOFError())
        try:
            mod.pause()  # tidak boleh melempar
        finally:
            builtins.input = orig


    def test_restart_self_uses_execv(self):
        """restart_self harus memanggil os.execv dengan interpreter + path tool."""
        mod = self._load()
        calls = []
        orig = mod.os.execv
        mod.os.execv = lambda exe, argv: calls.append((exe, argv))
        try:
            mod.restart_self("/usr/local/bin/opencode-tools")
        finally:
            mod.os.execv = orig
        self.assertEqual(len(calls), 1)
        exe, argv = calls[0]
        self.assertEqual(exe, sys.executable)
        self.assertEqual(argv[1], "/usr/local/bin/opencode-tools")

    def test_restart_self_handles_failure(self):
        mod = self._load()
        orig = mod.os.execv
        mod.os.execv = lambda *a: (_ for _ in ()).throw(OSError("boom"))
        try:
            self.assertFalse(mod.restart_self("/tmp/x"))
        finally:
            mod.os.execv = orig


class TestWindowsInstallerGuards(unittest.TestCase):
    """Penjaga statis install.ps1 — jalan tanpa PowerShell."""

    PS1 = os.path.join(ROOT, "install.ps1")

    def _src(self):
        with open(self.PS1, encoding="utf-8") as f:
            return f.read()

    def test_user_path_parts_forced_to_array(self):
        """PATH user harus dikumpulkan sebagai array, bukan string tunggal."""
        self.assertIn("@($UserPath -split", self._src())

    def test_launcher_uses_oem_encoding_not_ascii(self):
        """Launcher .cmd tidak boleh ditulis ASCII (path non-ASCII jadi '?')."""
        src = self._src()
        self.assertNotIn("Text.Encoding]::ASCII", src)
        self.assertIn("Get-OemEncoding", src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
