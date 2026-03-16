
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QLabel, 
                                 QLineEdit, QTextEdit, QDialogButtonBox, QPushButton, QFrame, QComboBox)
from PySide6.QtCore import Qt
from src.core.session import current_session
import pandas as pd

class OverrideDialog(QDialog):
    def __init__(self, row_index, parent=None):
        super().__init__(parent)
        self.row_index = row_index
        self.setWindowTitle("Manual Override & Correction")
        self.resize(500, 450)
        
        # Get Data
        self.results_df = current_session.results_df
        row_data = self.results_df.iloc[row_index]
        
        layout = QVBoxLayout(self)
        
        # Info Frame
        info_frame = QFrame()
        info_frame.setObjectName("InfoFrame")
        inf_layout = QFormLayout(info_frame)
        
        # Show key columns
        for key in current_session.primary_keys:
             inf_layout.addRow(f"{key}:", QLabel(str(row_data[key])))
             
        # Show status
        status_lbl = QLabel(str(row_data['STATUS']))
        if "FAIL" in str(row_data['STATUS']):
             status_lbl.setProperty("status", "fail")
        inf_layout.addRow("Current Status:", status_lbl)
             
        layout.addWidget(info_frame)
        
        # --- Value Correction Section ---
        correction_group = QFrame()
        correction_group.setStyleSheet("margin-top: 10px;")
        c_layout = QVBoxLayout(correction_group)
        
        c_layout.addWidget(QLabel("Select Column to Correct (Optional):"))
        self.combo_col = QComboBox()
        
        # Populate with relevant columns (e.g. ones that failed)
        # Find cols with _DIFF
        self.failed_cols = []
        all_cols = self.results_df.columns
        for col in all_cols:
            if col.endswith('_DIFF') and row_data[col]:
                # This caused a fail
                base = col[:-5] # Amount
                self.failed_cols.append(f"{base}_A")
                self.failed_cols.append(f"{base}_B")
                
        # If no specific diffs (e.g. missing row), just show all mapped/A/B cols
        if not self.failed_cols:
            self.failed_cols = [c for c in all_cols if '_A' in c or '_B' in c]
            
        self.combo_col.addItem("(No Data Correction - Just Override Status)", None)
        self.combo_col.addItems(self.failed_cols)
        
        c_layout.addWidget(self.combo_col)
        
        c_layout.addWidget(QLabel("New Value:"))
        self.txt_value = QLineEdit()
        self.txt_value.setPlaceholderText("Enter corrected value")
        c_layout.addWidget(self.txt_value)
        
        # Pre-fill value logic
        self.combo_col.currentIndexChanged.connect(self.on_col_changed)
        
        layout.addWidget(correction_group)
        
        # Reason
        layout.addWidget(QLabel("Override Reason (Required):"))
        self.txt_reason = QTextEdit()
        self.txt_reason.setMaximumHeight(80)
        layout.addWidget(self.txt_reason)
        
        # Buttons
        btn_box = QDialogButtonBox()
        self.btn_save = btn_box.addButton("Save & Override", QDialogButtonBox.ButtonRole.AcceptRole)
        self.btn_cancel = btn_box.addButton("Cancel", QDialogButtonBox.ButtonRole.RejectRole)
        
        self.btn_save.clicked.connect(self.save_override)
        self.btn_cancel.clicked.connect(self.reject)
        
        self.btn_save.setObjectName("PrimaryButton")
        
        layout.addWidget(btn_box)
        
    def on_col_changed(self):
        col = self.combo_col.currentText()
        if col and col != "(No Data Correction - Just Override Status)":
             val = self.results_df.iloc[self.row_index][col]
             self.txt_value.setText(str(val))
        else:
             self.txt_value.clear()
             
    def save_override(self):
        reason = self.txt_reason.toPlainText().strip()
        if not reason:
            self.txt_reason.setPlaceholderText("Reason is required!")
            self.txt_reason.setProperty("error", True)
            self.txt_reason.style().unpolish(self.txt_reason)
            self.txt_reason.style().polish(self.txt_reason)
            return
            
        # 1. Update Data if selected
        col_to_update = self.combo_col.currentText()
        new_val = self.txt_value.text()
        
        if col_to_update and col_to_update in self.failed_cols:
             # Update the cell
             # We must ensure we update the underlying dataframe correctly
             idx_pos = self.results_df.columns.get_loc(col_to_update)
             
             # Attempt to cast type if possible?
             # For now, store as string or matches existing type
             self.results_df.iloc[self.row_index, idx_pos] = new_val
             
             # Also, clear the Diff flag if we are correcting it?
             # E.g. if I correct Amount_A, I expect Amount_DIFF to be False now?
             # This is tricky without re-running engine logic.
             # Simplest: Manually clear the diff flag for this pair
             base = col_to_update[:-2] # Remove _A or _B
             diff_col = f"{base}_DIFF"
             if diff_col in self.results_df.columns:
                 self.results_df.iloc[self.row_index, self.results_df.columns.get_loc(diff_col)] = False
                 
        # 2. Update Status
        self.results_df.iloc[self.row_index, self.results_df.columns.get_loc('STATUS')] = 'PASS_MANUAL'
        
        # 3. Log Audit
        audit_entry = {
            "key": str(self.results_df.iloc[self.row_index][current_session.primary_keys[0]]),
            "reason": reason,
            "column_corrected": col_to_update,
            "new_value": new_val
        }
        current_session.overrides.append(audit_entry)
        
        self.accept()
