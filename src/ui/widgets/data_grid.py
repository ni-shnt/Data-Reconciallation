from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
import pandas as pd

class DataFrameModel(QAbstractTableModel):
    def __init__(self, data: pd.DataFrame = pd.DataFrame()):
        super().__init__()
        self._data = data
        
    def rowCount(self, parent=QModelIndex()):
        return self._data.shape[0]
        
    def columnCount(self, parent=QModelIndex()):
        return self._data.shape[1]
        
    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
            
        if role == Qt.ItemDataRole.DisplayRole:
            val = self._data.iloc[index.row(), index.column()]
            if pd.isna(val):
                return ""
            return str(val)
            
        return None
        
    def headerData(self, section, orientation, role):
        if role == Qt.ItemDataRole.DisplayRole:
            if orientation == Qt.Orientation.Horizontal:
                return str(self._data.columns[section])
            if orientation == Qt.Orientation.Vertical:
                return str(self._data.index[section])
        return None
