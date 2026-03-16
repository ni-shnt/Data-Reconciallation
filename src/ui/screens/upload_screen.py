from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QSplitter, 
                                 QPushButton, QLabel, QTableView, QHeaderView, QComboBox, 
                                 QSpinBox, QFrame, QMessageBox)
from PySide6.QtCore import Qt
import pandas as pd
from src.ui.widgets.file_drop import FileDropArea
from src.ui.widgets.data_grid import DataFrameModel
from src.core.session import current_session

class UploadScreen(QWidget):
    def __init__(self, next_callback=None):
        super().__init__()
        self.next_callback = next_callback
        
        layout = QVBoxLayout(self)
        
        # --- Header Section ---
        header_layout = QHBoxLayout()
        header = QLabel("1. Data Load & Key Definition")
        header.setStyleSheet("font-size: 18px; font-weight: bold; color: #2C3E50;")
        header_layout.addWidget(header)
        header_layout.addStretch()
        
        # Row Limit Control
        header_layout.addWidget(QLabel("Preview Rows:"))
        self.spin_limit = QSpinBox()
        self.spin_limit.setRange(1, 1000)
        self.spin_limit.setValue(10)
        self.spin_limit.setToolTip("Number of rows to load for preview")
        self.spin_limit.editingFinished.connect(self.update_previews)
        header_layout.addWidget(self.spin_limit)
        
        layout.addLayout(header_layout)
        
        # --- Main Splitter (File A | File B) ---
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Panel A
        self.panel_a = self.create_upload_panel("System A (Source)", is_target=False)
        splitter.addWidget(self.panel_a)
        
        # Panel B
        self.panel_b = self.create_upload_panel("System B (Target)", is_target=True)
        splitter.addWidget(self.panel_b)
        
        # Set initial sizes to equal
        splitter.setSizes([500, 500])
        splitter.setCollapsible(0, False)
        splitter.setCollapsible(1, False)
        
        layout.addWidget(splitter, stretch=1)
        
        # --- Key Selection Area (Bottom) ---
        key_frame = QFrame()
        key_frame.setStyleSheet("background-color: #F8F9FA; border-top: 2px solid #BDC3C7; padding: 15px;")
        key_layout = QVBoxLayout(key_frame)
        
        key_layout.addWidget(QLabel("Unique Identifier Selection:"))
        
        kf_hbox = QHBoxLayout()
        
        # Key A
        kf_hbox.addWidget(QLabel("Key (A):"))
        self.combo_source = QComboBox()
        self.combo_source.setMinimumWidth(200)
        kf_hbox.addWidget(self.combo_source)
        
        kf_hbox.addWidget(QLabel("↔"))
        
        # Key B
        kf_hbox.addWidget(QLabel("Key (B):"))
        self.combo_target = QComboBox()
        self.combo_target.setMinimumWidth(200)
        kf_hbox.addWidget(self.combo_target)
        
        kf_hbox.addStretch()
        
        # Validation Label
        self.lbl_validation = QLabel("")
        self.lbl_validation.setStyleSheet("color: #E67E22; font-weight: bold; margin-left: 20px;")
        kf_hbox.addWidget(self.lbl_validation)
        
        key_layout.addLayout(kf_hbox)
        layout.addWidget(key_frame)
        
        # --- Action Bar ---
        action_bar = QHBoxLayout()
        action_bar.addStretch()
        self.btn_next = QPushButton("Next: Map Columns")
        self.btn_next.setStyleSheet("""
            QPushButton {
                background-color: #3498DB; color: white; padding: 10px 20px;
                font-weight: bold; border-radius: 4px;
            }
            QPushButton:hover { background-color: #2980B9; }
            QPushButton:disabled { background-color: #BDC3C7; }
        """)
        self.btn_next.clicked.connect(self.on_next)
        # self.btn_next.setEnabled(False) # Require validation first
        action_bar.addWidget(self.btn_next)
        
        layout.addLayout(action_bar)
        
    def create_upload_panel(self, title, is_target):
        container = QWidget()
        vbox = QVBoxLayout(container)
        vbox.setContentsMargins(0,0,0,0)
        
        lbl = QLabel(title)
        lbl.setStyleSheet("font-weight: bold; margin-bottom: 5px;")
        vbox.addWidget(lbl)
        
        # Pass table_view ref to callback
        table_view = QTableView()
        if is_target:
            self.table_b = table_view
        else:
            self.table_a = table_view
            
        drop_area = FileDropArea()
        drop_area.fileDropped.connect(lambda p: self.load_data(p, is_target, table_view))
        vbox.addWidget(drop_area)
        
        # Preview Table - Styling
        table_view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive) 
        table_view.horizontalHeader().setStretchLastSection(True)
        table_view.setAlternatingRowColors(True)
        vbox.addWidget(table_view) # Expands by default in VBox if drop area is fixed size?
        # Drop area defaults to minimal vertical size?
        
        return container
        
    def load_data(self, path, is_target, table_view):
        try:
            limit = self.spin_limit.value()
            
            # 1. Full Load for Processing (threaded ideally, simplified here)
            if path.endswith('.csv'):
                df = pd.read_csv(path)
            else:
                df = pd.read_excel(path)
            
            # 2. Update Preview
            preview_df = df.head(limit)
            model = DataFrameModel(preview_df)
            table_view.setModel(model)
            
            # 3. Update Session
            if is_target:
                current_session.target_df = df
                current_session.target_path = path
            else:
                current_session.source_df = df
                current_session.source_path = path
                
            self.refresh_keys()
            
        except Exception as e:
            QMessageBox.critical(self, "Load Error", f"Failed to load file: {e}")
            
    def refresh_keys(self):
        """Update Dropdowns based on loaded data"""
        if current_session.source_df is not None:
             cur_a = self.combo_source.currentText()
             self.combo_source.clear()
             self.combo_source.addItems(current_session.source_df.columns.astype(str))
             if cur_a: self.combo_source.setCurrentText(cur_a)
             
        if current_session.target_df is not None:
             cur_b = self.combo_target.currentText()
             self.combo_target.clear()
             self.combo_target.addItems(current_session.target_df.columns.astype(str))
             if cur_b: self.combo_target.setCurrentText(cur_b)

    def update_previews(self):
        """Update both preview tables based on current limit"""
        limit = self.spin_limit.value()
        
        if current_session.source_df is not None:
            preview_a = current_session.source_df.head(limit)
            self.table_a.setModel(DataFrameModel(preview_a))
            
        if current_session.target_df is not None:
            preview_b = current_session.target_df.head(limit)
            self.table_b.setModel(DataFrameModel(preview_b))

    def on_next(self):
        key_a = self.combo_source.currentText()
        key_b = self.combo_target.currentText()
        
        if not key_a or not key_b:
            QMessageBox.warning(self, "Validation", "Please select keys for both files.")
            return
            
        # Check uniqueness
        # (Simplified logic from before)
        is_unique_a = current_session.source_df[key_a].is_unique if current_session.source_df is not None else False
        is_unique_b = current_session.target_df[key_b].is_unique if current_session.target_df is not None else False
        
        if not is_unique_a or not is_unique_b:
             self.lbl_validation.setText(f"Warning: Duplicates found in keys! A:{is_unique_a}, B:{is_unique_b}")
             # Let them proceed but warn
        else:
             self.lbl_validation.setText("")
             
        current_session.primary_keys = [key_a]
        current_session.mappings[key_a] = key_b
        
        if self.next_callback:
            self.next_callback()
