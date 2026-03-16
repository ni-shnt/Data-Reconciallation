
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                                 QLabel, QTableWidget, QTableWidgetItem, QHeaderView, 
                                 QComboBox, QTabWidget, QCheckBox, QMessageBox, QDoubleSpinBox)
from PySide6.QtCore import Qt, Signal
from src.core.session import current_session
from src.ui.screens.value_rule_dialog import ValueRuleDialog

class MappingWidget(QWidget):
    comparisonRequested = Signal()

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        self.tabs = QTabWidget()
        self.tabs.addTab(self.create_mapping_tab(), "Column Mapping")
        self.tabs.addTab(self.create_rules_tab(), "Comparison Rules")
        
        layout.addWidget(self.tabs)
        
        # Action Button
        self.btn_compare = QPushButton("Run Comparison")
        self.btn_compare = QPushButton("Run Comparison")
        self.btn_compare.setObjectName("PrimaryButton")
        # Inline styles removed
        self.btn_compare.clicked.connect(self.on_compare)
        layout.addWidget(self.btn_compare)

    def create_mapping_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Toolbar
        toolbar = QHBoxLayout()
        self.btn_automap = QPushButton("Auto-Map by Name")
        # Give button a distinct style or keep as is, it's a secondary action.
        self.btn_automap.clicked.connect(self.auto_map)
        toolbar.addWidget(self.btn_automap)
        toolbar.addStretch()
        layout.addLayout(toolbar)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Source (A)", "Target (B)", "Key?", "Custom Logic", "Tol (+/-)"])
        
        # Adjust resize modes for better mapping view
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        
        # Add basic row alternating colors for readability
        self.table.setAlternatingRowColors(True)
        
        layout.addWidget(self.table)
        
        return widget

    def create_rules_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        self.chk_case = QCheckBox("Case Sensitive Comparison (e.g. 'A' != 'a')")
        self.chk_trim = QCheckBox("Trim Whitespace (e.g. ' A ' == 'A')")
        self.chk_trim.setChecked(True)
        self.chk_null = QCheckBox("Treat Empty Strings as NULL")
        self.chk_null.setChecked(True)
        
        layout.addWidget(self.chk_case)
        layout.addWidget(self.chk_trim)
        layout.addWidget(self.chk_null)
        
        # Numeric Tolerance
        tol_layout = QHBoxLayout()
        tol_layout.addWidget(QLabel("Numeric Fault Tolerance (+/-):"))
        self.spin_tol = QDoubleSpinBox()
        self.spin_tol.setRange(0.0, 1000000.0)
        self.spin_tol.setSingleStep(0.01)
        self.spin_tol.setDecimals(4)
        self.spin_tol.setValue(0.0)
        self.spin_tol.setToolTip("Allow differences within this range to pass (e.g. 0.01)")
        tol_layout.addWidget(self.spin_tol)
        tol_layout.addStretch()
        
        layout.addLayout(tol_layout)
        layout.addStretch()
        
        return widget

    def auto_map(self):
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

    def open_rule_dialog(self, col_name):
        current_rules = current_session.field_rules.get(col_name, {}).get('value_map', {})
        dlg = ValueRuleDialog(col_name, current_rules, self)
        if dlg.exec():
            # Update session
            if col_name not in current_session.field_rules:
                current_session.field_rules[col_name] = {}
            current_session.field_rules[col_name]['value_map'] = dlg.rules

    def refresh_mappings(self):
        """Populate the table with Source columns and dropdowns for Target."""
        if current_session.source_df is None or current_session.target_df is None:
            return
            
        src_cols = current_session.source_df.columns
        tgt_cols = list(current_session.target_df.columns)
        tgt_cols.insert(0, "(Unmapped)")
        
        self.table.setRowCount(len(src_cols))
        
        for i, col_a in enumerate(src_cols):
            # Column A (Read Only)
            item_a = QTableWidgetItem(col_a)
            item_a.setFlags(item_a.flags() ^ Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 0, item_a)
            
            # Column B (ComboBox)
            combo = QComboBox()
            combo.addItems(tgt_cols)
            self.table.setCellWidget(i, 1, combo)
            
            # Key Checkbox
            chk_key = QCheckBox()
            chk_container = QWidget()
            chk_layout = QHBoxLayout(chk_container)
            chk_layout.addWidget(chk_key)
            chk_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            chk_layout.setContentsMargins(0,0,0,0)
            self.table.setCellWidget(i, 2, chk_container)
            
            # Custom Rule Button
            btn_rule = QPushButton("Rules")
            btn_rule.clicked.connect(lambda checked, c=col_a: self.open_rule_dialog(c))
            self.table.setCellWidget(i, 3, btn_rule)
            
            # Tolerance SpinBox
            spin_tol = QDoubleSpinBox()
            spin_tol.setRange(0.0, 1000000.0)
            spin_tol.setSingleStep(0.01)
            spin_tol.setDecimals(4)
            spin_tol.setValue(0.0) # Default 0 (Use global or strict)
            spin_tol.setToolTip("Set specific tolerance for this column (0 = use global)")
            self.table.setCellWidget(i, 4, spin_tol)
            
            # Pre-fill if already mapped or auto-detect
            if col_a in current_session.mappings:
                index = combo.findText(current_session.mappings[col_a])
                if index >= 0:
                    combo.setCurrentIndex(index)
                    
                # Restore Key selection
                if col_a in current_session.primary_keys:
                    chk_key.setChecked(True)
                    
                # Restore Tolerance if exists
                if col_a in current_session.field_rules:
                    tol = current_session.field_rules[col_a].get("numeric_tolerance", 0.0)
                    spin_tol.setValue(tol)
            else:
                 # Check exact match default
                 index = combo.findText(col_a)
                 if index >= 0:
                     combo.setCurrentIndex(index)

    def on_compare(self):
        # Update Session Rules
        current_session.global_rules["case_sensitive"] = self.chk_case.isChecked()
        current_session.global_rules["trim_whitespace"] = self.chk_trim.isChecked()
        current_session.global_rules["trim_whitespace"] = self.chk_trim.isChecked()
        current_session.global_rules["empty_is_null"] = self.chk_null.isChecked()
        current_session.global_rules["numeric_tolerance"] = self.spin_tol.value()
        
        # Save mappings & Keys
        current_session.mappings = {}
        current_session.primary_keys = []
        
        mapped_any = False
        
        for row in range(self.table.rowCount()):
            col_a = self.table.item(row, 0).text()
            
            # Get internal widgets
            combo = self.table.cellWidget(row, 1)
            val_b = combo.currentText()
            
            chk_container = self.table.cellWidget(row, 2)
            chk_key = chk_container.findChild(QCheckBox)
            is_key = chk_key.isChecked()
            
            if val_b != "(Unmapped)":
                current_session.mappings[col_a] = val_b
                mapped_any = True
                
                # Get Tolerance
                spin_tol = self.table.cellWidget(row, 4)
                tol = spin_tol.value()
                
                # Save to field rules
                if col_a not in current_session.field_rules:
                    current_session.field_rules[col_a] = {}
                current_session.field_rules[col_a]["numeric_tolerance"] = tol
                
                if is_key:
                    current_session.primary_keys.append(col_a)
                
        if not mapped_any:
             QMessageBox.warning(self, "Validation", "Please map at least one column.")
             return
             
        if not current_session.primary_keys:
             QMessageBox.warning(self, "Validation", "Please select at least one column as a 'Key' (checkbox) for matching.")
             return
             
        self.comparisonRequested.emit()
