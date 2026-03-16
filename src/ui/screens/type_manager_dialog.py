from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, 
                                 QTableWidgetItem, QPushButton, QLabel, QHeaderView, 
                                 QComboBox, QMessageBox, QTabWidget, QWidget, QSpinBox, 
                                 QLineEdit)
from PySide6.QtCore import Qt
import pandas as pd
from src.core.session import current_session

class TypeManagerDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Manage Data Types")
        self.resize(900, 600) # Wider for options
        
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("Review and change column data types before comparison."))
        layout.addWidget(QLabel("Note: Invalid conversions will result in empty values (NaN)."))
        
        self.tabs = QTabWidget()
        self.tabs.addTab(self.create_tab("source"), "Source Data (A)")
        self.tabs.addTab(self.create_tab("target"), "Target Data (B)")
        layout.addWidget(self.tabs)
        
        # Footer
        footer = QHBoxLayout()
        self.btn_apply = QPushButton("Apply Changes")
        self.btn_apply.setObjectName("PrimaryButton")
        self.btn_cancel = QPushButton("Cancel")
        
        footer.addStretch()
        footer.addWidget(self.btn_cancel)
        footer.addWidget(self.btn_apply)
        layout.addLayout(footer)
        
        self.btn_apply.clicked.connect(self.apply_changes)
        self.btn_cancel.clicked.connect(self.reject)
        
    def create_tab(self, which):
        # Create table for Source or Target
        table = QTableWidget()
        table.setColumnCount(4)
        table.setHorizontalHeaderLabels(["Column Name", "Current Type", "New Type", "Options / Format"])
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        
        # Populate
        df = current_session.source_df if which == "source" else current_session.target_df
        
        if df is not None:
            table.setRowCount(len(df.columns))
            for i, col in enumerate(df.columns):
                # Name
                table.setItem(i, 0, QTableWidgetItem(col))
                
                # Cur Type
                curr_type = str(df[col].dtype)
                table.setItem(i, 1, QTableWidgetItem(curr_type))
                
                # New Type Combo
                combo = QComboBox()
                combo.addItems(["(No Change)", "String (Text)", "Integer (Whole Num)", "Float (Decimal)", "DateTime"])
                # Connect change signal
                combo.currentTextChanged.connect(lambda text, r=i, t=table: self.on_type_changed(r, t, text))
                
                table.setCellWidget(i, 2, combo)
                
                # Default Option (Empty)
                table.setCellWidget(i, 3, QWidget()) # Spacer
                
        # Store ref
        if which == "source":
            self.table_source = table
        else:
            self.table_target = table
            
        return table

    def on_type_changed(self, row, table, text):
        """Update the Options column based on selected type"""
        # Clear existing widget
        table.setCellWidget(row, 3, QWidget())
        
        if "DateTime" in text:
            # Date Format Combo
            fmt_combo = QComboBox()
            fmt_combo.setEditable(True)
            fmt_combo.setPlaceholderText("Select or Type Format")
            fmt_combo.addItems([
                "Auto-Detect",
                "%Y-%m-%d",       # 2023-01-31
                "%d/%m/%Y",       # 31/01/2023
                "%m/%d/%Y",       # 01/31/2023
                "%d-%m-%Y",       # 31-01-2023
                "%Y/%m/%d %H:%M:%S" # Timestamp
            ])
            table.setCellWidget(row, 3, fmt_combo)
            
        elif "Float" in text:
            # Decimal Places Spinbox
            spin_frame = QWidget()
            h = QHBoxLayout(spin_frame)
            h.setContentsMargins(0,0,0,0)
            h.addWidget(QLabel("Decimal Places:"))
            spin = QSpinBox()
            spin.setRange(0, 10)
            spin.setValue(2)
            spin.setSpecialValueText("None") # Value 0 can be none? OR use -1
            spin.setRange(-1, 10)
            spin.setValue(-1) # Default: No rounding
            h.addWidget(spin)
            table.setCellWidget(row, 3, spin_frame)

    def apply_changes(self):
        try:
            # Source
            if current_session.source_df is not None:
                self._process_table(self.table_source, current_session.source_df)
                
            # Target
            if current_session.target_df is not None:
                self._process_table(self.table_target, current_session.target_df)
                
            QMessageBox.information(self, "Success", "Data types updated successfully.")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to convert types: {str(e)}")

    def _process_table(self, table, df):
        for row in range(table.rowCount()):
            col_name = table.item(row, 0).text()
            combo = table.cellWidget(row, 2)
            selection = combo.currentText()
            
            if selection == "(No Change)":
                continue
                
            # Conversion Logic
            try:
                if "String" in selection:
                    df[col_name] = df[col_name].astype(str)
                elif "Integer" in selection:
                    temp = pd.to_numeric(df[col_name], errors='coerce')
                    df[col_name] = temp.astype('Int64') 
                elif "Float" in selection:
                    # Check for rounding option
                    opt_widget = table.cellWidget(row, 3)
                    decimals = -1
                    if isinstance(opt_widget, QWidget) and opt_widget.layout():
                        # It's the spin layout
                         spin = opt_widget.findChild(QSpinBox)
                         if spin: decimals = spin.value()
                    
                    df[col_name] = pd.to_numeric(df[col_name], errors='coerce')
                    
                    if decimals >= 0:
                        df[col_name] = df[col_name].round(decimals)
                        
                elif "DateTime" in selection:
                    # Check for format option
                    opt_widget = table.cellWidget(row, 3)
                    fmt = None
                    if isinstance(opt_widget, QComboBox):
                        txt = opt_widget.currentText()
                        if txt != "Auto-Detect" and txt.strip():
                            fmt = txt
                            
                    if fmt:
                        df[col_name] = pd.to_datetime(df[col_name], format=fmt, errors='coerce')
                    else:
                        df[col_name] = pd.to_datetime(df[col_name], errors='coerce')
                        
            except Exception as e:
                print(f"Warning: Could not convert {col_name} to {selection}: {e}")
