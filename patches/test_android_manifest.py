import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ANDROID = '{http://schemas.android.com/apk/res/android}'


class AccessibilityManifestTest(unittest.TestCase):
    def test_accessibility_service_is_exported_for_system_binding(self):
        manifest_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('AndroidManifest.xml')
        root = ET.parse(manifest_path).getroot()
        service = next(
            (item for item in root.findall('.//service')
             if item.get(ANDROID + 'name') == '.MiyareAccessibilityService'),
            None,
        )
        self.assertIsNotNone(service, 'MiyareAccessibilityService is missing from AndroidManifest')
        self.assertEqual(service.get(ANDROID + 'permission'), 'android.permission.BIND_ACCESSIBILITY_SERVICE')
        self.assertEqual(service.get(ANDROID + 'exported'), 'true',
                         'The system must be able to bind to the accessibility service')
        actions = [node.get(ANDROID + 'name') for node in service.findall('.//action')]
        self.assertIn('android.accessibilityservice.AccessibilityService', actions)


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0]])
