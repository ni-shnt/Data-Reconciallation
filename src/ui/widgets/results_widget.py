
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                                 QLabel, QTableView, QHeaderView, QMenu, QMessageBox)
from PySide6.QtCore import Qt, QAbstractTableModel
from PySide6.QtGui import QColor, QAction
import pandas as pd
from src.core.session import current_session
from src.core.engine import ReconEngine
from src.ui.screens.override_dialog import OverrideDialog

class ResultsModel(QAbstractTableModel):
    def __init__(self, data: pd.DataFrame):
        super().__init__()
        self._data = data
        
    def rowCount(self, parent=None):
        return self._data.shape[0]
        
    def columnCount(self, parent=None):
        return self._data.shape[1]
        
    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid(): return None
        
        col_name = self._data.columns[index.column()]
        # Skip special columns for display? Or show them? 
        # Usually internal columns like _merge, STATUS, _DIFF shouldn't be main display if user wants "clean"
        # But for debugging let's show them or maybe color code them.
        
        if role == Qt.ItemDataRole.DisplayRole:
            val = self._data.iloc[index.row(), index.column()]
            if pd.isna(val): return ""
            return str(val)
            
        if role == Qt.ItemDataRole.BackgroundRole:
            # Row Color based on STATUS (Base color)
            if 'STATUS' not in self._data.columns: return None
            
            row_idx = index.row()
            status = self._data.iloc[row_idx]['STATUS']
            
            # Default constants
            COLOR_RED = QColor("#FADBD8")
            COLOR_YELLOW = QColor("#FCF3CF")
            COLOR_GREEN = QColor("#EAFAF1")
            COLOR_BLUE = QColor("#D6EAF8")
            COLOR_WHITE = QColor("#FFFFFF")
            
            base_color = COLOR_WHITE
            
            if status == 'FAIL':
                base_color = COLOR_RED
            elif 'MISSING' in str(status):
                base_color = COLOR_YELLOW
            elif status == 'PASS_MANUAL':
                base_color = COLOR_BLUE
            elif status == 'PASS':
                base_color = COLOR_GREEN
                
            # Cell Specific Override for Mismatches
            # Check if this column is a _A or _B column that has a _DIFF counterpart
            if status == 'FAIL':
                # Parse column name
                if col_name.endswith('_A') or col_name.endswith('_B'):
                    base_name = col_name[:-2]
                    diff_col = f"{base_name}_DIFF"
                    
                    if diff_col in self._data.columns:
                        # Check if this specific cell failed
                        is_diff = self._data.iloc[row_idx][diff_col]
                        if is_diff:
                            # Darker Red for specific cell?
                            return QColor("#E74C3C").lighter(160) # Bright red
            
            return base_color
                
        return None
        
    def flags(self, index):
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        return super().flags(index) | Qt.ItemFlag.ItemIsEditable

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if index.isValid() and role == Qt.ItemDataRole.EditRole:
            col_name = self._data.columns[index.column()]
            self._data.iloc[index.row(), index.column()] = value
            
            # Auto-update status to manual pass if value changed?
            # Or just let them save. Let's auto-update status to PASS_MANUAL
            # This is a bit aggressive but user friendly for "correction"
            if 'STATUS' in self._data.columns:
                 self._data.iloc[index.row(), self._data.columns.get_loc('STATUS')] = 'PASS_MANUAL'
                 
                 # Also clear diff flag if it was a diff column?
                 # If I edit Amount_A, maybe I should clear Amount_DIFF?
                 # Too complex to guess user intent. Just update status.
            
            self.dataChanged.emit(index, index, [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.BackgroundRole])
            return True
        return False

    def headerData(self, section, orientation, role):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return str(self._data.columns[section])
        return None

from src.ui.widgets.summary_dashboard import SummaryDashboard

class ResultsWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.engine = ReconEngine()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Header Row (Title + Export)
        header_layout = QHBoxLayout()
        header = QLabel("Comparison Results")
        header.setObjectName("HeaderLabel")
        header_layout.addWidget(header)
        header_layout.addStretch()
        
        btn_export = QPushButton("Export Excel Report")
        btn_export.setObjectName("PrimaryButton")
        btn_export.clicked.connect(self.export_to_excel)
        header_layout.addWidget(btn_export)
        
        layout.addLayout(header_layout)
        
        # Dashboard (Progress & Stats)
        self.dashboard = SummaryDashboard()
        layout.addWidget(self.dashboard)
        
        # Grid
        self.table = QTableView()
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.open_context_menu)
        self.table.doubleClicked.connect(self.on_double_click)
        layout.addWidget(self.table)

    def run_comparison(self):
        # self.lbl_stats.setText("Processing...") # No label anymore
        # Use dashboard to show loading? Or just cursor wait.
        pass # Dashboard handles numbers
        
        # Run Engine
        try:
             # Basic check if mapping exists
            if not current_session.mappings:
                QMessageBox.warning(self, "Configuration", "Please map columns first.")
                return False

            # Temporary: Attempt to infer Primary Key if not set
            if not current_session.primary_keys:
                 # Default to first mapped source column
                 first_key = list(current_session.mappings.keys())[0]
                 current_session.primary_keys = [first_key]
            
            results = self.engine.run_comparison()
            
            # Create Model
            self.model = ResultsModel(results)
            self.table.setModel(self.model)
            
            self.update_stats()
            return True
            
        except Exception as e:
            QMessageBox.critical(self, "Comparison Error", f"Error during comparison: {str(e)}")
            import traceback
            # traceback.print_exc()
            return False

    def update_stats(self):
        results = current_session.results_df
        if results is None: return
        
        total = len(results)
        fails = len(results[results['STATUS'] == 'FAIL'])
        overridden = len(results[results['STATUS'] == 'PASS_MANUAL'])
        missing = len(results[results['STATUS'].str.contains('MISSING', na=False)])
        passed = total - fails - missing - overridden
        
        missing = len(results[results['STATUS'].str.contains('MISSING', na=False)])
        passed = total - fails - missing - overridden
        
        self.dashboard.update_data(total, passed, fails, missing, overridden)
        # self.lbl_stats.setStyleSheet("font-weight: bold; font-size: 14px; color: #2C3E50;") # Handled by QSS/obj name

    def open_context_menu(self, position):
        menu = QMenu()
        idx = self.table.indexAt(position)
        if idx.isValid():
            override_action = QAction("Manual Override / Audit", self)
            override_action.triggered.connect(lambda: self.open_override(idx.row()))
            menu.addAction(override_action)
        menu.exec(self.table.viewport().mapToGlobal(position))
        
    def on_double_click(self, index):
        # Double click to override still works, but now single click allows editing too?
        # QAbstractItemView usually enters edit mode on double click or F2.
        # If we enable editing, double click might trigger edit instead of our dialog.
        # Let's check view triggers. By default DoubleClicked triggers edit.
        # We might want to keep our custom dialog for "Audit" reasons, or just let them edit.
        # The user said "unable to update manually any cell", implying they want to just type.
        # So maybe we rely on inline editing primarily.
        
        # But if they want to enter a *Reason*, the dialog is needed.
        # Let's keep the dialog bound to Double Click?
        # If I return ItemIsEditable, double click will try to open editor.
        # I will disconnect double click from open_override if editing is enabled, 
        # OR use a modifier, or right click context menu only for dialog.
        
        # Actually, let's allow inline editing (default behavior) AND keep context menu for advanced override.
        pass # Let default edit behavior happen?
        # But wait, self.table.doubleClicked is connected to on_double_click.
        # This signal is emitted *after* the double click.
        # If the view starts editing, this signal might still fire. 
        # I'll comment out the connection to on_double_click to prioritize inline editing.
        # self.open_override(index.row())
        pass
        
    def open_override(self, row_index):
        dlg = OverrideDialog(row_index, self)
        if dlg.exec():
            # Refresh view by resetting model layout
            self.table.model().layoutChanged.emit()
            self.update_stats()

    def export_to_excel(self):
        from PySide6.QtWidgets import QFileDialog, QMessageBox
        
        if current_session.results_df is None:
             QMessageBox.warning(self, "Export", "No results to export.")
             return
             
        path, _ = QFileDialog.getSaveFileName(self, "Export Results", "", "Excel Workbook (*.xlsx)")
        if not path:
            return
            
        if not path.endswith('.xlsx'):
            path += '.xlsx'
            
        try:
            # Prepare Export
            with pd.ExcelWriter(path, engine='xlsxwriter') as writer:
                workbook = writer.book
                
                # --- Sheet 1: Summary ---
                results = current_session.results_df
                total = len(results)
                fails = len(results[results['STATUS'] == 'FAIL'])
                overridden = len(results[results['STATUS'] == 'PASS_MANUAL'])
                missing = len(results[results['STATUS'].str.contains('MISSING', na=False)])
                passed = total - fails - missing - overridden
                
                summary_data = {
                    'Metric': ['Total Records', 'Match (Pass)', 'Mismatch (Fail)', 'Missing', 'Manual Override', 'Export Date'],
                    'Value': [
                        total, passed, fails, missing, overridden,
                        pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")
                    ]
                }
                pd.DataFrame(summary_data).to_excel(writer, sheet_name='Summary', index=False)
                
                # Format Summary
                ws_summary = writer.sheets['Summary']
                ws_summary.set_column('A:A', 20)
                ws_summary.set_column('B:B', 15)
                
                # --- Sheet 2: Detailed Results ---
                sheet_name = 'Detailed Comparison'
                results.to_excel(writer, sheet_name=sheet_name, index=False)
                worksheet = writer.sheets[sheet_name]
                
                (max_row, max_col) = results.shape
                
                # Formats
                fmt_red_row = workbook.add_format({'bg_color': '#FFC7CE', 'font_color': '#9C0006'}) # Row style (no bold)
                fmt_red_cell = workbook.add_format({'bg_color': '#FFC7CE', 'font_color': '#9C0006', 'bold': True, 'font_size': 12}) # Cell style
                
                fmt_green = workbook.add_format({'bg_color': '#C6EFCE', 'font_color': '#006100'})
                fmt_yellow = workbook.add_format({'bg_color': '#FFEB9C', 'font_color': '#9C6500'})
                fmt_blue = workbook.add_format({'bg_color': '#AED6F1', 'font_color': '#1B4F72'})
                
                # Find Column Indices
                headers = results.columns.tolist()
                status_idx = headers.index('STATUS') if 'STATUS' in headers else -1
                
                # Helper to convert index to Excel col (A, B... AA)
                def get_col_letter(col_idx):
                    string = ""
                    while col_idx >= 0:
                        string = chr(65 + (col_idx % 26)) + string
                        col_idx = (col_idx // 26) - 1
                    return string

                # --- Cell Level Highlighting for Diffs (Priority 1: Add First) ---
                # Iterate over columns to find _DIFF columns and supply conditional formatting to their data columns
                for i, col_name in enumerate(headers):
                    if col_name.endswith('_DIFF'):
                        # This is a diff column. e.g. "Amount_DIFF"
                        base_name = col_name[:-5] # "Amount"
                        
                        # Find indices of Amount_A and Amount_B
                        col_a = f"{base_name}_A"
                        col_b = f"{base_name}_B"
                        
                        diff_letter = get_col_letter(i)
                        
                        # Highlight cell in A if Diff is True
                        if col_a in headers:
                            idx_a = headers.index(col_a)
                            letter_a = get_col_letter(idx_a)
                            worksheet.conditional_format(f"{letter_a}2:{letter_a}{max_row+1}", {
                                'type': 'formula',
                                'criteria': f'=${diff_letter}2=TRUE', # If Diff col is True
                                'format': fmt_red_cell # Highlight the data cell Red BOLD LARGE
                            })
                            
                        # Highlight cell in B if Diff is True
                        if col_b in headers:
                            idx_b = headers.index(col_b)
                            letter_b = get_col_letter(idx_b)
                            worksheet.conditional_format(f"{letter_b}2:{letter_b}{max_row+1}", {
                                'type': 'formula',
                                'criteria': f'=${diff_letter}2=TRUE',
                                'format': fmt_red_cell
                            })
                            
                # --- Row Level Formatting (Priority 2: Add Second) ---
                if status_idx >= 0:
                    status_col = get_col_letter(status_idx)
                    # Range for data (excluding header)
                    data_range = f"A2:{get_col_letter(max_col-1)}{max_row+1}"
                    
                    # Missing
                    worksheet.conditional_format(data_range, {
                        'type': 'formula',
                        'criteria': f'=ISNUMBER(SEARCH("MISSING", ${status_col}2))',
                        'format': fmt_yellow
                    })
                    # Pass
                    worksheet.conditional_format(data_range, {
                        'type': 'formula',
                        'criteria': f'=${status_col}2="PASS"',
                        'format': fmt_green
                    })
                     # Manual
                    worksheet.conditional_format(data_range, {
                        'type': 'formula',
                        'criteria': f'=${status_col}2="PASS_MANUAL"',
                        'format': fmt_blue
                    })
                    # Fail (Base Red - ROW)
                    worksheet.conditional_format(data_range, {
                        'type': 'formula',
                        'criteria': f'=${status_col}2="FAIL"',
                        'format': fmt_red_row
                    })
                    
                # Auto-fit columns
                for i, col in enumerate(results.columns):
                    # Check length of column header and first few rows
                    max_len = len(str(col)) + 2
                    worksheet.set_column(i, i, min(max_len, 50))
             
            QMessageBox.information(self, "Export Successful", f"Detailed report saved to {path}\nIncludes Summary and Detailed Comparison sheets.")
             
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to export: {str(e)}")
            import traceback
            traceback.print_exc()
