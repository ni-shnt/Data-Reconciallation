from PySide6.QtWidgets import (QMainWindow, QVBoxLayout, QWidget, QSplitter, 
                               QSizePolicy, QStackedWidget, QPushButton, QHBoxLayout,
                               QMessageBox)
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QIcon
from src.ui.widgets.data_loader_widget import DataLoaderWidget
from src.ui.widgets.mapping_widget import MappingWidget
from src.ui.widgets.results_widget import ResultsWidget
from src.ui.styles import load_stylesheet
from src.core.session import current_session

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("Data Reconciliation")
        self.resize(1400, 900)
        
        # --- Toolbar ---
        toolbar = self.addToolBar("Main Toolbar")
        toolbar.setMovable(False)
        toolbar.setObjectName("MainToolbar")
        toolbar.setStyleSheet("QToolBar { background: #FFFFFF; border-bottom: 1px solid #E5E7E9; spacing: 10px; padding: 5px; }")
        
        # Spacer
        empty = QWidget()
        empty.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        toolbar.addWidget(empty)
        
        # Styled Reset Button
        btn_reset = QPushButton("Reset App")
        btn_reset.setIcon(QIcon("assets/icons/delete.png"))
        btn_reset.setObjectName("DangerButton") 
        btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reset.clicked.connect(self.reset_app)
        toolbar.addWidget(btn_reset)
        
        # --- Main Layout (Stacked Widget) ---
        self.stacked_widget = QStackedWidget()
        self.setCentralWidget(self.stacked_widget)
        
        # --- Page 1: Configuration (Loader + Mapping) ---
        self.page_config = QWidget()
        config_layout = QVBoxLayout(self.page_config)
        config_layout.setContentsMargins(0, 0, 0, 0)
        
        # Splitter for Loader (left) and Mapping (right)
        config_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        self.loader_widget = DataLoaderWidget()
        self.mapping_widget = MappingWidget()
        
        config_splitter.addWidget(self.loader_widget)
        config_splitter.addWidget(self.mapping_widget)
        
        # Give Column Mapping more space (approx 1:2.5 ratio)
        config_splitter.setSizes([400, 1000])
        
        config_layout.addWidget(config_splitter)
        self.stacked_widget.addWidget(self.page_config)
        
        # --- Page 2: Results ---
        self.page_results = QWidget()
        results_layout = QVBoxLayout(self.page_results)
        
        # Back Button Header
        back_layout = QHBoxLayout()
        btn_back = QPushButton("← Back to Configuration")
        btn_back.setObjectName("SecondaryButton")
        btn_back.clicked.connect(self.go_to_config)
        back_layout.addWidget(btn_back)
        back_layout.addStretch()
        results_layout.addLayout(back_layout)
        
        self.results_widget = ResultsWidget()
        results_layout.addWidget(self.results_widget)
        
        self.stacked_widget.addWidget(self.page_results)
        
        # --- Connections ---
        # 1. Data Loaded -> Refresh Mappings
        self.loader_widget.dataLoaded.connect(self.on_data_loaded)
        
        # 2. Compare Requested -> Run Comparison
        self.mapping_widget.comparisonRequested.connect(self.run_comparison)
        
        # Status Bar
        self.statusBar().showMessage("Ready. Please upload Source and Target files.")

    def on_data_loaded(self):
        self.mapping_widget.refresh_mappings()
        self.statusBar().showMessage("Data loaded. Please map columns.")

    def run_comparison(self):
        self.statusBar().showMessage("Running comparison...")
        success = self.results_widget.run_comparison()
        
        if success:
            self.statusBar().showMessage("Comparison complete. Showing results.")
            self.stacked_widget.setCurrentWidget(self.page_results)
        else:
            self.statusBar().showMessage("Comparison failed. Please fix configuration.")

    def go_to_config(self):
        self.stacked_widget.setCurrentWidget(self.page_config)
        self.statusBar().showMessage("Returned to configuration.")

    def reset_app(self):
        confirm = QMessageBox.question(
            self, 
            "Reset All Progress", 
            "Are you sure you want to clear all data and reset the application? This cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if confirm == QMessageBox.StandardButton.Yes:
            # 1. Clear Session
            current_session.reset()
            
            # 2. Reset UI Components
            # Loader
            self.loader_widget.clear_file(is_target=False)
            self.loader_widget.clear_file(is_target=True)
            
            # Mapping
            self.mapping_widget.refresh_mappings()
            
            # Results
            if hasattr(self.results_widget, "dashboard"):
                self.results_widget.dashboard.update_data(0, 0, 0, 0, 0)
            self.results_widget.table.setModel(None)
            
            # Return to Step 1
            self.stacked_widget.setCurrentWidget(self.page_config)
            
            self.statusBar().showMessage("Application reset.")
