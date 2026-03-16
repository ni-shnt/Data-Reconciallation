from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QComboBox, 
                                 QPushButton, QLabel, QFrame, QMessageBox)
from PySide6.QtCore import Qt
from src.core.session import current_session

class KeySelectionScreen(QWidget):
    def __init__(self, back_callback=None, next_callback=None):
        super().__init__()
        self.back_callback = back_callback
        self.next_callback = next_callback
        
        layout = QVBoxLayout(self)
        
        # Header
        header = QLabel("2. Select Unique Identifiers")
        header.setStyleSheet("font-size: 18px; font-weight: bold; color: #2C3E50;")
        layout.addWidget(header)
        
        description = QLabel("Select the column that uniquely identifies each record in both files.")
        description.setStyleSheet("color: #7F8C8D; margin-bottom: 20px;")
        layout.addWidget(description)
        
        # Selection Area
        selection_frame = QFrame()
        selection_frame.setStyleSheet("background-color: #F8F9FA; border-radius: 8px; padding: 20px;")
        frame_layout = QHBoxLayout(selection_frame)
        
        # Source Key
        self.combo_source = QComboBox()
        self.combo_source.setPlaceholderText("Select Key for System A")
        frame_layout.addWidget(QLabel("System A Key:"))
        frame_layout.addWidget(self.combo_source)
        
        # Icon
        frame_layout.addWidget(QLabel("↔"))
        
        # Target Key
        self.combo_target = QComboBox()
        self.combo_target.setPlaceholderText("Select Key for System B")
        frame_layout.addWidget(QLabel("System B Key:"))
        frame_layout.addWidget(self.combo_target)
        
        layout.addWidget(selection_frame)
        
        # Validation Info
        self.lbl_validation = QLabel("")
        self.lbl_validation.setStyleSheet("color: #E67E22; font-weight: bold; margin-top: 10px;")
        layout.addWidget(self.lbl_validation)
        
        layout.addStretch()
        
        # Footer
        footer = QHBoxLayout()
        self.btn_back = QPushButton("Back")
        self.btn_back.clicked.connect(self.on_back)
        footer.addWidget(self.btn_back)
        
        footer.addStretch()
        
        self.btn_next = QPushButton("Next: Map Columns")
        self.btn_next.setStyleSheet("background-color: #3498DB; color: white; padding: 10px 20px; font-weight: bold;")
        self.btn_next.clicked.connect(self.on_next)
        footer.addWidget(self.btn_next)
        
        layout.addLayout(footer)
        
    def refresh_columns(self):
        """Called when entering this screen to reload columns from session."""
        self.combo_source.clear()
        self.combo_target.clear()
        
        if current_session.source_df is not None:
            self.combo_source.addItems(current_session.source_df.columns.astype(str))
            
        if current_session.target_df is not None:
            self.combo_target.addItems(current_session.target_df.columns.astype(str))
            
    def on_back(self):
        if self.back_callback:
            self.back_callback()
            
    def on_next(self):
        key_a = self.combo_source.currentText()
        key_b = self.combo_target.currentText()
        
        if not key_a or not key_b:
            self.lbl_validation.setText("Please select a key for both files.")
            return
            
        # Validation Logic
        # Check uniqueness
        is_unique_a = current_session.source_df[key_a].is_unique
        is_unique_b = current_session.target_df[key_b].is_unique
        
        if not is_unique_a or not is_unique_b:
            msg = []
            if not is_unique_a: msg.append(f"System A key '{key_a}' has duplicates.")
            if not is_unique_b: msg.append(f"System B key '{key_b}' has duplicates.")
            
            warning = " | ".join(msg)
            self.lbl_validation.setText(warning)
            
            # Non-blocking warning? Or strict?
            # For now, let's warn but allow proceed if user insists (or block).
            # Design said "show warnings".
            
        current_session.primary_keys = [key_a] # For now update just the list
        # We might need a dict to map KeyA -> KeyB if they have different names but same content
        # For simplicity, assuming the join key logic might need to handle different names.
        current_session.mappings[key_a] = key_b # Treat it as a mapping too
        
        if self.next_callback:
            self.next_callback()
