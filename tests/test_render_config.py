import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class RenderConfigTests(unittest.TestCase):
    def test_python_version_is_pinned(self):
        self.assertEqual((ROOT / ".python-version").read_text(encoding="utf-8").strip(), "3.12")

    def test_render_blueprint_declares_free_python_web_service(self):
        render_yaml = (ROOT / "render.yaml").read_text(encoding="utf-8")

        self.assertIn("type: web", render_yaml)
        self.assertIn("runtime: python", render_yaml)
        self.assertIn("plan: free", render_yaml)
        self.assertIn("region: frankfurt", render_yaml)
        self.assertIn("buildCommand: python -m pip install -r requirements.txt", render_yaml)
        self.assertIn("startCommand: uvicorn web_app:app --host 0.0.0.0 --port $PORT --proxy-headers", render_yaml)
        self.assertIn("healthCheckPath: /healthz", render_yaml)
        self.assertIn("autoDeployTrigger: checksPass", render_yaml)
        self.assertIn("IMPORTER_OUTPUT_ROOT", render_yaml)
        self.assertIn("/tmp/products-importer", render_yaml)
        self.assertIn("IMPORTER_CLEANUP_DOWNLOADS", render_yaml)
        self.assertIn("sync: false", render_yaml)


if __name__ == "__main__":
    unittest.main()
