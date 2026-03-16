from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                                 QLabel, QTableView, QHeaderView, QMenu)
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
        
        if role == Qt.ItemDataRole.DisplayRole:
            val = self._data.iloc[index.row(), index.column()]
            if pd.isna(val): return ""
            return str(val)
            
        if role == Qt.ItemDataRole.BackgroundRole:
            # Row Color based on STATUS
            status = self._data.iloc[index.row()]['STATUS']
            if status == 'FAIL':
                return QColor("#FADBD8") # Light Red
            elif status == 'MISSING_IN_B':
                return QColor("#FCF3CF") # Yellow
            elif status == 'MISSING_IN_A':
                return QColor("#FCF3CF")
            elif status == 'PASS_MANUAL':
                return QColor("#D6EAF8") # Blue for override
            elif status == 'PASS':
                return QColor("#EAFAF1") # Green
                
        return None
        
    def headerData(self, section, orientation, role):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return str(self._data.columns[section])
        return None

class ResultsScreen(QWidget):
    def __init__(self, back_callback=None):
        super().__init__()
        self.back_callback = back_callback
        self.engine = ReconEngine()
        
        layout = QVBoxLayout(self)
        
        # Header
        header_layout = QHBoxLayout()
        header = QLabel("5. Comparison Results")
        header.setStyleSheet("font-size: 18px; font-weight: bold; color: #2C3E50;")
        header_layout.addWidget(header)
        header_layout.addStretch()
        
        self.lbl_stats = QLabel("Running...")
        header_layout.addWidget(self.lbl_stats)
        layout.addLayout(header_layout)
        
        # Grid
        self.table = QTableView()
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.open_context_menu)
        self.table.doubleClicked.connect(self.on_double_click)
        layout.addWidget(self.table)
        
        # Footer
        footer = QHBoxLayout()
        btn_back = QPushButton("Back")
        btn_back.clicked.connect(self.on_back)
        footer.addWidget(btn_back)
        
        btn_export = QPushButton("Export Excel")
        btn_export.setStyleSheet("background-color: #27AE60; color: white;")
        btn_export.clicked.connect(self.export_to_excel)
        footer.addWidget(btn_export)
        
        layout.addLayout(footer)

    def export_to_excel(self):
        from PySide6.QtWidgets import QFileDialog, QMessageBox
        
        if current_session.results_df is None:
             return
             
        path, _ = QFileDialog.getSaveFileName(self, "Export Results", "", "Excel Files (*.xlsx)")
        if not path:
            return
            
        try:
            # Multi-sheet export with formatting
            with pd.ExcelWriter(path, engine='xlsxwriter') as writer:
                workbook = writer.book
                
                # --- Sheet 1: Summary ---
                summary_data = {
                    'Metric': ['Total Records', 'Matched (Pass)', 'Failed', 'Missing', 'Overrides', 'Export Date'],
                    'Value': [
                        len(current_session.results_df),
                        len(current_session.results_df[current_session.results_df['STATUS'] == 'PASS']),
                        len(current_session.results_df[current_session.results_df['STATUS'] == 'FAIL']),
                        len(current_session.results_df[current_session.results_df['STATUS'].str.contains('MISSING', na=False)]),
                        len(current_session.results_df[current_session.results_df['STATUS'] == 'PASS_MANUAL']),
                        pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")
                    ]
                }
                pd.DataFrame(summary_data).to_excel(writer, sheet_name='Summary', index=False)
                
                # --- Sheet 2: Detailed Results ---
                df = current_session.results_df
                sheet_name = 'Comparison Results'
                df.to_excel(writer, sheet_name=sheet_name, index=False)
                
                worksheet = writer.sheets[sheet_name]
                (max_row, max_col) = df.shape
                
                # Format Definitions
                fmt_red = workbook.add_format({'bg_color': '#FFC7CE', 'font_color': '#9C0006'})
                fmt_green = workbook.add_format({'bg_color': '#C6EFCE', 'font_color': '#006100'})
                fmt_yellow = workbook.add_format({'bg_color': '#FFEB9C', 'font_color': '#9C6500'})
                fmt_blue = workbook.add_format({'bg_color': '#AED6F1', 'font_color': '#1B4F72'})
                
                # Get STATUS column index
                status_col_idx = df.columns.get_loc('STATUS')
                # xlsxwriter is 0-indexed. 'A1' is (0, 0).
                # Conditional Format based on STATUS column
                # Apply to entire row? No, xlsxwriter conditional format usually applies to range based on formula.
                
                # Apply row highlighting
                rng = f"A2:{chr(65+max_col)}{max_row+1}" # A2:Z100
                
                # Formula based formatting for rows is tricky with pandas/xlsxwriter integration sometimes.
                # Simpler: Just highlight the STATUS cell or iterate? 
                # Iteration is slow for large files.
                # Use conditional_format with formula
                
                # We need the column letter for STATUS.
                # Function to convert index to letter (0->A, 26->AA)
                def idx_to_col(idx):
                    if idx < 26: return chr(65 + idx)
                    return "A" + chr(65 + idx - 26) # lazy approx logic for < 52 cols
                    
                status_letter = idx_to_col(status_col_idx)
                
                # Red (Fail)
                worksheet.conditional_format(1, 0, max_row, max_col-1, {
                    'type': 'formula',
                    'criteria': f'=${status_letter}2="FAIL"',
                    'format': fmt_red
                })
                # Green (Pass)
                worksheet.conditional_format(1, 0, max_row, max_col-1, {
                    'type': 'formula',
                    'criteria': f'=${status_letter}2="PASS"',
                    'format': fmt_green
                })
                # Yellow (Missing)
                worksheet.conditional_format(1, 0, max_row, max_col-1, {
                    'type': 'formula',
                    'criteria': f'=ISNUMBER(SEARCH("MISSING", ${status_letter}2))',
                    'format': fmt_yellow
                })
                 # Blue (Manual)
                worksheet.conditional_format(1, 0, max_row, max_col-1, {
                    'type': 'formula',
                    'criteria': f'=${status_letter}2="PASS_MANUAL"',
                    'format': fmt_blue
                })
                
                # Adjust column widths
                for i, col in enumerate(df.columns):
                    max_len = max(df[col].astype(str).map(len).max(), len(col)) + 2
                    worksheet.set_column(i, i, min(max_len, 50))
                    
            QMessageBox.information(self, "Export Successful", f"Detailed report saved to {path}")
            
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to export: {str(e)}")

    def open_context_menu(self, position):
        menu = QMenu()
        idx = self.table.indexAt(position)
        if idx.isValid():
            override_action = QAction("Manual Override / Audit", self)
            override_action.triggered.connect(lambda: self.open_override(idx.row()))
            menu.addAction(override_action)
        menu.exec(self.table.viewport().mapToGlobal(position))
        
    def on_double_click(self, index):
        self.open_override(index.row())
        
    def open_override(self, row_index):
        dlg = OverrideDialog(row_index, self)
        if dlg.exec():
            # Refresh view
            # In QAbstractTableModel, we should emit dataChanged, but simplest is reset model for now
            # Or emit a signal.
            self.model.layoutChanged.emit()
            self.update_stats()
        
    def run_comparison(self):
        self.lbl_stats.setText("Processing...")
        
        # Run Engine
        try:
            results = self.engine.run_comparison()
            
            # Create Model
            self.model = ResultsModel(results)
            self.table.setModel(self.model)
            
            self.update_stats()
            
        except Exception as e:
            self.lbl_stats.setText(f"Error: {str(e)}")
            
    def update_stats(self):
        results = current_session.results_df
        if results is None: return
        
        total = len(results)
        fails = len(results[results['STATUS'] == 'FAIL'])
        overridden = len(results[results['STATUS'] == 'PASS_MANUAL'])
        missing = len(results[results['STATUS'].str.contains('MISSING', na=False)])
        passed = total - fails - missing - overridden
        
        self.lbl_stats.setText(f"Total: {total} | Pass: {passed} | Fail: {fails} | Missing: {missing} | Override: {overridden}")
        self.lbl_stats.setStyleSheet("font-weight: bold; font-size: 14px;")

    def on_back(self):
        if self.back_callback:
            self.back_callback()
