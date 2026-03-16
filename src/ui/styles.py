from PySide6.QtCore import QFile, QTextStream

def load_stylesheet():
    f = QFile("src/ui/styles.qss")
    if not f.exists():
        return ""
    f.open(QFile.ReadOnly | QFile.Text)
    ts = QTextStream(f)
    stylesheet = ts.readAll()
    f.close()
    return stylesheet
