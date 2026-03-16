from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QFileDialog
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QPixmap, QIcon

class FileDropArea(QFrame):
    fileDropped = Signal(str)
    
    def __init__(self, title="Drop File Here"):
        super().__init__()
        
        self.setAcceptDrops(True)
        self.setObjectName("FileDropArea")
        
        # Styles
        # Inline styles removed in favor of global QSS and dynamic properties
        self.setProperty("hasFile", False)
        
        layout = QVBoxLayout(self)
        
        # Icon Label
        self.icon_label = QLabel()
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.load_icon("assets/icons/upload.svg")
        
        self.label = QLabel(title)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setObjectName("SubHeaderLabel") # Use SubHeader style
        
        self.path_label = QLabel("No file selected")
        self.path_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.path_label.setObjectName("StatusLabel")
        
        layout.addStretch()
        layout.addWidget(self.icon_label)
        layout.addWidget(self.label)
        layout.addWidget(self.path_label)
        layout.addStretch()
        
    def load_icon(self, path):
        pixmap = QPixmap(path)
        if not pixmap.isNull():
             # Scale if needed, but 24x24 or 48x48 is fine
             self.icon_label.setPixmap(pixmap.scaled(48, 48, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            
    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            file_path = urls[0].toLocalFile()
            self.set_file(file_path)
            self.fileDropped.emit(file_path)
            
    def mousePressEvent(self, event):
        # Open file dialog on click
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Data File", "", "Excel/CSV Files (*.xlsx *.xls *.csv)")
        if file_path:
            self.set_file(file_path)
            self.fileDropped.emit(file_path)
            
    def set_file(self, path):
        self.path_label.setText(path.split('/')[-1])
        self.label.setText("File Loaded")
        self.load_icon("assets/icons/file.svg")
        
        # Update property and refresh style
        self.setProperty("hasFile", True)
        self.style().unpolish(self)
        self.style().polish(self)

    def reset(self):
        """Resets the drop area to initial state."""
        self.path_label.setText("No file selected")
        self.label.setText("Drop File Here")
        self.load_icon("assets/icons/upload.svg")
        
        self.setProperty("hasFile", False)
        self.style().unpolish(self)
        self.style().polish(self)
