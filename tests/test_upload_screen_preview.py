import sys
import os
import unittest
from unittest.mock import MagicMock
import pandas as pd
from PySide6.QtWidgets import QApplication

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.ui.screens.upload_screen import UploadScreen
from src.core.session import current_session

app = QApplication.instance()
if not app:
    app = QApplication(sys.argv)

class TestUploadScreenPreview(unittest.TestCase):
    def setUp(self):
        self.screen = UploadScreen()
        
        # Create a dummy dataframe with 20 rows
        data = {'col1': range(20), 'col2': range(20)}
        self.df = pd.DataFrame(data)
        
        current_session.source_df = self.df
        current_session.target_df = self.df.copy()
        
        # Populate tables initially (simulating file load)
        # We need to manually trigger what load_data does or just call update_previews
        # Since load_data calls setModel, we can just rely on update_previews for the test 
        # provided we set the session dfs.
        
        # But create_upload_panel caches table_a and table_b
        # Let's ensure they are initialized
        self.assertIsNotNone(self.screen.table_a)
        self.assertIsNotNone(self.screen.table_b)

    def test_preview_update(self):
        # 1. Set limit to 5
        self.screen.spin_limit.setValue(5)
        self.screen.spin_limit.editingFinished.emit()
        
        # Check rows in table A
        model_a = self.screen.table_a.model()
        self.assertEqual(model_a.rowCount(), 5)
        
        # Check rows in table B
        model_b = self.screen.table_b.model()
        self.assertEqual(model_b.rowCount(), 5)
        
        # 2. Set limit to 15
        self.screen.spin_limit.setValue(15)
        self.screen.spin_limit.editingFinished.emit()
        
        # Check rows in table A
        model_a = self.screen.table_a.model()
        self.assertEqual(model_a.rowCount(), 15)
        
        # Check rows in table B
        model_b = self.screen.table_b.model()
        self.assertEqual(model_b.rowCount(), 15)

if __name__ == '__main__':
    unittest.main()
