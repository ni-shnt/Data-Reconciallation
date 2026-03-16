
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QSplitter, 
                                 QLabel, QTableView, QHeaderView, QSpinBox, 
                                 QMessageBox, QFrame, QPushButton, QMenu)
from PySide6.QtCore import Qt, Signal
import pandas as pd
from src.ui.widgets.file_drop import FileDropArea
from src.ui.widgets.data_grid import DataFrameModel
from src.core.session import current_session
from src.ui.screens.type_manager_dialog import TypeManagerDialog
from src.ui.widgets.data_grid import DataFrameModel
from src.core.session import current_session
from src.ui.screens.type_manager_dialog import TypeManagerDialog
from src.ui.widgets.data_type_header import DataTypeHeader
from PySide6.QtGui import QIcon

class DataLoaderWidget(QWidget):
    dataLoaded = Signal() # Signal emitted when any data is loaded

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        # --- Header Section ---
        header_layout = QHBoxLayout()
        header = QLabel("1. Data Upload & Preview")
        header.setObjectName("HeaderLabel")
        header_layout.addWidget(header)
        
        # Type Manager Button
        btn_types = QPushButton("Manage Data Types")
        btn_types.setIcon(QIcon("assets/icons/edit.svg"))
        btn_types.clicked.connect(self.open_type_manager)
        header_layout.addWidget(btn_types)
        
        header_layout.addStretch()
        
        # Row Limit Control
        lbl_preview = QLabel("Preview Rows:")
        # lbl_preview.setStyleSheet("font-weight: bold; color: #555;") # Handled by global QSS
        header_layout.addWidget(lbl_preview)
        
        self.spin_limit = QSpinBox()
        self.spin_limit.setRange(1, 1000)
        self.spin_limit.setValue(10)
        self.spin_limit.setToolTip("Number of rows to load for preview")
        # Use valueChanged for real-time updates as requested
        self.spin_limit.valueChanged.connect(self.update_previews)
        header_layout.addWidget(self.spin_limit)
        
        layout.addLayout(header_layout)

        # --- Main Splitter (File A | File B) ---
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Panel A
        self.panel_a = self.create_upload_panel("Source File (A)", is_target=False)
        splitter.addWidget(self.panel_a)
        
        # Panel B
        self.panel_b = self.create_upload_panel("Target File (B)", is_target=True)
        splitter.addWidget(self.panel_b)
        
        # Set initial sizes to equal
        splitter.setSizes([500, 500])
        splitter.setCollapsible(0, False)
        splitter.setCollapsible(1, False)
        
        layout.addWidget(splitter)

    def create_upload_panel(self, title, is_target):
        container = QWidget()
        vbox = QVBoxLayout(container)
        vbox.setContentsMargins(0, 5, 0, 0)
        
        # Header Row (Label + Delete Button)
        header_hbox = QHBoxLayout()
        
        lbl = QLabel(title)
        lbl.setObjectName("SubHeaderLabel")
        header_hbox.addWidget(lbl)
        
        header_hbox.addStretch()
        
        btn_delete = QPushButton()
        btn_delete.setIcon(QIcon("assets/icons/delete.png"))
        btn_delete.setFixedSize(28, 28)
        btn_delete.setToolTip("Remove this file")
        # Connect delete
        btn_delete.clicked.connect(lambda: self.clear_file(is_target))
        header_hbox.addWidget(btn_delete)
        
        vbox.addLayout(header_hbox)
        
        # Drop Area
        drop_area = FileDropArea()
        drop_area.fileDropped.connect(lambda p: self.load_data(p, is_target))
        drop_area.setMaximumHeight(130) # Restrict drop area height
        vbox.addWidget(drop_area, 0)    # 0 stretch factor
        
        # Preview Table
        table_view = QTableView()
        
        # Custom Header
        header = DataTypeHeader(Qt.Orientation.Horizontal, table_view)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        header.typeChangeRequested.connect(lambda i, p: self.show_header_menu_by_index(i, p, table_view, is_target))
        
        table_view.setHorizontalHeader(header)
        
        table_view.setAlternatingRowColors(True)
        table_view.setSortingEnabled(False) # Keep it simple for preview
        
        vbox.addWidget(table_view, 1) # 1 stretch factor to consume all remaining space
        
        if is_target:
            self.table_b = table_view
            self.drop_b = drop_area
        else:
            self.table_a = table_view
            self.drop_a = drop_area
            
        return container
        
    def clear_file(self, is_target):
        """Removes the specific file from session and resets UI."""
        if is_target:
            current_session.target_df = None
            current_session.target_path = ""
            self.drop_b.reset() # Implement reset in FileDropArea or just setText
            # FileDropArea might not have reset. Let's check or just set_file(None)
            # Assuming set_file handles None or we re-instantiate?
            # Let's assume we can set label back to default.
            self.drop_b.findChild(QLabel).setText("Drag & Drop File Here\nor Click to Browse") # Dirty hack? 
            # Better: Add reset to FileDropArea. For now, manual reset.
            self.drop_b.setStyleSheet("#FileDropArea { border: 2px dashed #BDC3C7; background-color: #FFFFFF; }")
            self.drop_b.setProperty("hasFile", False)
            self.drop_b.style().unpolish(self.drop_b)
            self.drop_b.style().polish(self.drop_b)
            
            self.table_b.setModel(None)
        else:
            current_session.source_df = None
            current_session.source_path = ""
            self.drop_a.findChild(QLabel).setText("Drag & Drop File Here\nor Click to Browse")
            self.drop_a.setStyleSheet("#FileDropArea { border: 2px dashed #BDC3C7; background-color: #FFFFFF; }")
            self.drop_a.setProperty("hasFile", False)
            self.drop_a.style().unpolish(self.drop_a)
            self.drop_a.style().polish(self.drop_a)
            
            self.table_a.setModel(None)
            
        self.dataLoaded.emit() # Refresh downstream (will clear mappings)

    def load_data(self, path, is_target):
        try:
            limit = self.spin_limit.value()
            
            # Read file
            if path.lower().endswith('.csv'):
                df = pd.read_csv(path)
            elif path.lower().endswith(('.xls', '.xlsx')):
                df = pd.read_excel(path)
            else:
                raise ValueError("Unsupported file format")
            
            # Update Session
            if is_target:
                current_session.target_df = df
                current_session.target_path = path
                self.drop_b.set_file(path) # Update UI visual
                if hasattr(self.table_b.horizontalHeader(), "dataframe_ref"):
                     self.table_b.horizontalHeader().dataframe_ref = df
            else:
                current_session.source_df = df
                current_session.source_path = path
                self.drop_a.set_file(path) # Update UI visual
                if hasattr(self.table_a.horizontalHeader(), "dataframe_ref"):
                     self.table_a.horizontalHeader().dataframe_ref = df
                
            # Update Preview
            self.update_previews()
            
            # Notify parent/other widgets
            self.dataLoaded.emit()
            
        except Exception as e:
            QMessageBox.critical(self, "Load Error", f"Failed to load file: {str(e)}")

    def update_previews(self):
        """Update both preview tables based on current limit"""
        limit = self.spin_limit.value()
        
        if current_session.source_df is not None:
            preview_a = current_session.source_df.head(limit)
            self.table_a.setModel(DataFrameModel(preview_a))
            
        if current_session.target_df is not None:
            preview_b = current_session.target_df.head(limit)
            self.table_b.setModel(DataFrameModel(preview_b))
            
        if current_session.target_df is not None:
            preview_b = current_session.target_df.head(limit)
            self.table_b.setModel(DataFrameModel(preview_b))
            
    def open_type_manager(self):
        if current_session.source_df is None and current_session.target_df is None:
            QMessageBox.warning(self, "No Data", "Please load at least one file first.")
            return
            
        dlg = TypeManagerDialog(self)
        if dlg.exec():
            # Refresh previews if types changed
            self.update_previews()

    def show_header_menu_by_index(self, col_idx, global_pos, table, is_target):
        if is_target and current_session.target_df is None: return
        if not is_target and current_session.source_df is None: return
        
        self._show_menu_logic(col_idx, global_pos, is_target, table)

    def show_header_menu(self, pos, table, is_target):
        """Legacy context menu handler (keep for right click support if needed, but primary is now icon click)"""
        if is_target and current_session.target_df is None: return
        if not is_target and current_session.source_df is None: return
        
        col_idx = table.horizontalHeader().logicalIndexAt(pos)
        if col_idx < 0: return
        
        self._show_menu_logic(col_idx, table.horizontalHeader().mapToGlobal(pos), is_target, table)

    def _show_menu_logic(self, col_idx, global_pos, is_target, table):
        df = current_session.target_df if is_target else current_session.source_df
        col_name = df.columns[col_idx]
        
        menu = QMenu(self)
        menu.setStyleSheet("QMenu { background-color: #FFFFFF; border: 1px solid #BDC3C7; }")
        
        type_menu = menu.addMenu(f"Change Type ({col_name})")
        
        # Actions
        a_str = type_menu.addAction("To String")
        a_int = type_menu.addAction("To Integer")
        a_float = type_menu.addAction("To Float")
        a_date = type_menu.addAction("To DateTime")
        
        action = menu.exec(global_pos)
        
        # Determine strictness? For context menu, we use simple coercion
        new_type = None
        if action == a_str: new_type = "str"
        if action == a_int: new_type = "int"
        if action == a_float: new_type = "float"
        if action == a_date: new_type = "date"
        
        if new_type:
            self.quick_convert(df, col_name, new_type)
            self.update_previews()
            
            # Force repaint of header to show new icon
            table.horizontalHeader().viewport().update()
            
    def quick_convert(self, df, col, type_key):
        try:
            if type_key == "str":
                df[col] = df[col].astype(str)
            elif type_key == "int":
                temp = pd.to_numeric(df[col], errors='coerce')
                df[col] = temp.astype('Int64')
            elif type_key == "float":
                df[col] = pd.to_numeric(df[col], errors='coerce')
            elif type_key == "date":
                df[col] = pd.to_datetime(df[col], errors='coerce')
        except Exception as e:
            QMessageBox.warning(self, "Conversion Failed", f"Could not convert column: {e}")
