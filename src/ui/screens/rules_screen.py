from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                                 QLabel, QCheckBox, QGroupBox)
from src.core.session import current_session

class RulesScreen(QWidget):
    def __init__(self, back_callback=None, next_callback=None):
        super().__init__()
        self.back_callback = back_callback
        self.next_callback = next_callback
        
        layout = QVBoxLayout(self)
        
        header = QLabel("4. Configuration Rules")
        header.setStyleSheet("font-size: 18px; font-weight: bold; color: #2C3E50;")
        layout.addWidget(header)
        
        # Global Rules Group
        grp_global = QGroupBox("Global Comparison Rules")
        vbox_global = QVBoxLayout()
        
        self.chk_case = QCheckBox("Case Sensitive Comparison (e.g. 'A' != 'a')")
        self.chk_trim = QCheckBox("Trim Whitespace (e.g. ' A ' == 'A')")
        self.chk_trim.setChecked(True) # Default
        
        self.chk_null = QCheckBox("Treat Empty Strings as NULL")
        self.chk_null.setChecked(True)
        
        vbox_global.addWidget(self.chk_case)
        vbox_global.addWidget(self.chk_trim)
        vbox_global.addWidget(self.chk_null)
        grp_global.setLayout(vbox_global)
        
        layout.addWidget(grp_global)
        
        layout.addStretch()
        
        # Footer
        footer = QHBoxLayout()
        btn_back = QPushButton("Back")
        btn_back.clicked.connect(self.on_back)
        footer.addWidget(btn_back)
        footer.addStretch()
        
        self.btn_compare = QPushButton("Run Comparison")
        self.btn_compare.setStyleSheet("background-color: #2ECC71; color: white; padding: 10px 20px; font-weight: bold;")
        self.btn_compare.clicked.connect(self.on_compare)
        footer.addWidget(self.btn_compare)
        layout.addLayout(footer)
        
    def on_back(self):
        if self.back_callback:
            self.back_callback()
            
    def on_compare(self):
        # Update Session Rules
        current_session.global_rules["case_sensitive"] = self.chk_case.isChecked()
        current_session.global_rules["trim_whitespace"] = self.chk_trim.isChecked()
        current_session.global_rules["empty_is_null"] = self.chk_null.isChecked()
        
        if self.next_callback:
            self.next_callback()
