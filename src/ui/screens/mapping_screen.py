from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                                 QLabel, QTableWidget, QTableWidgetItem, QHeaderView, QComboBox)
from PySide6.QtCore import Qt
from src.core.session import current_session
from src.ui.screens.value_rule_dialog import ValueRuleDialog

class MappingScreen(QWidget):
    def __init__(self, back_callback=None, next_callback=None):
        super().__init__()
        self.back_callback = back_callback
        self.next_callback = next_callback
        
        layout = QVBoxLayout(self)
        
        # Header
        header = QLabel("3. Map Columns")
        header.setStyleSheet("font-size: 18px; font-weight: bold; color: #2C3E50;")
        layout.addWidget(header)
        
        # Toolbar
        toolbar = QHBoxLayout()
        self.btn_automap = QPushButton("Auto-Map by Name")
        self.btn_automap.clicked.connect(self.auto_map)
        toolbar.addWidget(self.btn_automap)
        toolbar.addStretch()
        layout.addLayout(toolbar)
        
        # Mapping Table
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["System A Column", "System B Column", "Custom Logic"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table)
        
        # Footer
        footer = QHBoxLayout()
        btn_back = QPushButton("Back")
        btn_back.clicked.connect(self.on_back)
        footer.addWidget(btn_back)
        footer.addStretch()
        
        self.btn_next = QPushButton("Next: Configure Rules")
        self.btn_next.setStyleSheet("background-color: #3498DB; color: white; padding: 10px 20px; font-weight: bold;")
        self.btn_next.clicked.connect(self.on_next)
        footer.addWidget(self.btn_next)
        layout.addLayout(footer)
        
    def refresh_mappings(self):
        """Populate the table with Source columns and dropdowns for Target."""
        if current_session.source_df is None or current_session.target_df is None:
            return
            
        src_cols = current_session.source_df.columns
        tgt_cols = list(current_session.target_df.columns)
        tgt_cols.insert(0, "(Unmapped)")
        
        self.table.setRowCount(len(src_cols))
        
        self.combos = [] # Keep refs
        
        for i, col_a in enumerate(src_cols):
            # Column A (Read Only)
            item_a = QTableWidgetItem(col_a)
            item_a.setFlags(item_a.flags() ^ Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 0, item_a)
            
            # Column B (ComboBox)
            combo = QComboBox()
            combo.setFocusPolicy(Qt.FocusPolicy.StrongFocus) # Keyboard Nav
            combo.addItems(tgt_cols)
            self.table.setCellWidget(i, 1, combo)
            self.combos.append(combo)
            
            # Custom Rule Button
            btn_rule = QPushButton("Rules")
            btn_rule.clicked.connect(lambda checked, c=col_a: self.open_rule_dialog(c))
            self.table.setCellWidget(i, 2, btn_rule)
            
            # Pre-select if already mapped or auto-detect
            if col_a in current_session.mappings:
                index = combo.findText(current_session.mappings[col_a])
                if index >= 0:
                    combo.setCurrentIndex(index)
            else:
                 # Check exact match default
                 index = combo.findText(col_a)
                 if index >= 0:
                     combo.setCurrentIndex(index)
                     
    def open_rule_dialog(self, col_name):
        current_rules = current_session.field_rules.get(col_name, {}).get('value_map', {})
        dlg = ValueRuleDialog(col_name, current_rules, self)
        if dlg.exec():
            # Update session
            if col_name not in current_session.field_rules:
                current_session.field_rules[col_name] = {}
            current_session.field_rules[col_name]['value_map'] = dlg.rules
            
            # Visual feedback?
            # Maybe change button text or color
            
    def auto_map(self):
        # fuzzy matching logic placeholder (Levenshtein)
        # for now, simple case-insensitive
        if current_session.source_df is None: return
        
        for row in range(self.table.rowCount()):
            col_a = self.table.item(row, 0).text()
            combo = self.table.cellWidget(row, 1)
            
            # Custom logic: if unmapped, try to find match
            if combo.currentIndex() == 0:
                normalized_a = col_a.lower().replace("_", "").replace(" ", "")
                
                # Check all target options
                for i in range(1, combo.count()):
                    target = combo.itemText(i)
                    normalized_t = target.lower().replace("_", "").replace(" ", "")
                    
                    if normalized_a == normalized_t:
                        combo.setCurrentIndex(i)
                        break
    
    def on_back(self):
        if self.back_callback:
            self.back_callback()
            
    def on_next(self):
        # Save mappings
        current_session.mappings = {}
        for row in range(self.table.rowCount()):
            col_a = self.table.item(row, 0).text()
            combo = self.table.cellWidget(row, 1)
            val_b = combo.currentText()
            
            if val_b != "(Unmapped)":
                current_session.mappings[col_a] = val_b
                
        if self.next_callback:
            self.next_callback()
