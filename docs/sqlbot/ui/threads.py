from PyQt5.QtCore import QThread, pyqtSignal

class QueryThread(QThread):
    chunk_received = pyqtSignal(dict)
    finished = pyqtSignal()
    error = pyqtSignal(str)

    def __init__(self, engine, question, db_schema, db_type):
        super().__init__()
        self.engine = engine
        self.question = question
        self.db_schema = db_schema
        self.db_type = db_type

    def run(self):
        try:
            for chunk in self.engine.smart_query(self.question, self.db_schema, self.db_type):
                self.chunk_received.emit(chunk)
            self.finished.emit()
        except Exception as e:
            self.error.emit(str(e))
