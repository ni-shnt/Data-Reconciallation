from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QProgressBar)
from PySide6.QtCore import Qt

class StatCard(QFrame):
    def __init__(self, title, value, color_hex):
        super().__init__()
        self.setObjectName("StatCard")
        # Color line
        self.setStyleSheet(f"#StatCard {{ border-left: 4px solid {color_hex}; background: white; border-radius: 4px; border: 1px solid #E5E7E9; border-left: 4px solid {color_hex}; }}")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 10, 15, 10)
        
        lbl_val = QLabel(str(value))
        lbl_val.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {color_hex};")
        layout.addWidget(lbl_val)
        
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #7F8C8D; font-size: 12px; font-weight: 600; text-transform: uppercase;")
        layout.addWidget(lbl_title)
        
    def set_value(self, val):
        self.findChild(QLabel).setText(str(val)) # Lazy find, assumimg first label is value

class SummaryDashboard(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 10)
        
        # 1. Cards Row
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(15)
        
        self.card_total = StatCard("Total Records", 0, "#2C3E50")
        self.card_pass = StatCard("Matched", 0, "#27AE60")
        self.card_fail = StatCard("Mismatched", 0, "#C0392B")
        self.card_missing = StatCard("Missing", 0, "#F1C40F")
        
        cards_layout.addWidget(self.card_total)
        cards_layout.addWidget(self.card_pass)
        cards_layout.addWidget(self.card_fail)
        cards_layout.addWidget(self.card_missing)
        
        layout.addLayout(cards_layout)
        
    def update_data(self, total, passed, failed, missing, overridden):
        # Update Cards
        self._update_card(self.card_total, total)
        self._update_card(self.card_pass, passed + overridden) # Count overrides as pass? Or separate?
        self._update_card(self.card_fail, failed)
        self._update_card(self.card_missing, missing)

    def _update_card(self, card, value):
        # Find the value label (first one created)
        # layout.itemAt(0).widget()
        card.layout().itemAt(0).widget().setText(str(value))
