from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, 
                                 QTableWidgetItem, QPushButton, QLabel, QHeaderView, QMessageBox)
from PySide6.QtCore import Qt

class ValueRuleDialog(QDialog):
    def __init__(self, col_name, current_rules, parent=None):
        super().__init__(parent)
        self.col_name = col_name
        self.rules = current_rules if current_rules else {}
        
        self.setWindowTitle(f"Custom Value Rules for '{col_name}'")
        self.resize(500, 400) # Size is fine inline
        
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("Define equivalent values (e.g. 'M' = 'Male')"))
        layout.addWidget(QLabel("System A Value -> System B Value"))
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["System A Value", "System B Value"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)
        
        # Toolbar
        btn_bar = QHBoxLayout()
        self.btn_add = QPushButton("+ Add Rule")
        self.btn_remove = QPushButton("- Remove")
        btn_bar.addWidget(self.btn_add)
        btn_bar.addWidget(self.btn_remove)
        btn_bar.addStretch()
        layout.addLayout(btn_bar)
        
        self.btn_add.clicked.connect(self.add_row)
        self.btn_remove.clicked.connect(self.remove_row)
        
        # Load existing
        self.load_rules()
        
        # Footer
        footer = QHBoxLayout()
        self.btn_save = QPushButton("Save Rules")
        self.btn_save.setObjectName("PrimaryButton")
        self.btn_cancel = QPushButton("Cancel")
        
        footer.addStretch()
        footer.addWidget(self.btn_cancel)
        footer.addWidget(self.btn_save)
        layout.addLayout(footer)
        
        self.btn_save.clicked.connect(self.on_save)
        self.btn_cancel.clicked.connect(self.reject)
        
    def load_rules(self):
        self.table.setRowCount(0)
        for val_a, val_b in self.rules.items():
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(val_a)))
            self.table.setItem(row, 1, QTableWidgetItem(str(val_b)))
            
    def add_row(self):
        row = self.table.rowCount()
        self.table.insertRow(row)
        
    def remove_row(self):
        curr = self.table.currentRow()
        if curr >= 0:
            self.table.removeRow(curr)
            
    def on_save(self):
        new_rules = {}
        for row in range(self.table.rowCount()):
            item_a = self.table.item(row, 0)
            item_b = self.table.item(row, 1)
            
            val_a = item_a.text().strip() if item_a else ""
            val_b = item_b.text().strip() if item_b else ""
            
            if val_a:
                new_rules[val_a] = val_b
                
        self.rules = new_rules
        self.accept()
