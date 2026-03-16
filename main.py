import sys
from PySide6.QtWidgets import QApplication
from src.ui.main_window import MainWindow
from src.ui.styles import load_stylesheet

def main():
    app = QApplication(sys.argv)
    
    # Load global style
    app.setStyleSheet(load_stylesheet()) 
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
