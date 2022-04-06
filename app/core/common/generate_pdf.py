# from PyQt5.QtCore import QUrl
# from PyQt5 import QtWidgets, QtWebEngineWidgets


class Pdf:
    def __init__(self, htmls):
        self._htmls = htmls
        self._current_path = ""

    #     self.app = QtWidgets.QApplication([])
    #     self.page = QtWebEngineWidgets.QWebEnginePage()

    # def run(self):
    #     self.page.loadFinished.connect(self.handle_load_finished)
    #     self.page.pdfPrintingFinished.connect(self.handle_print_finished)
    #     self.app.exec_()

    # def convert(self):
    #     self._htmls = iter(self._htmls)
    #     self._fetch_next()

    # def _fetch_next(self):
    #     try:
    #         self._current_path = next(self._htmls)
    #     except StopIteration:
    #         return False
    #     else:
    #         self.page.load(QUrl.fromLocalFile(self._current_path))
    #     return True

    # def handle_load_finished(self, status):
    #     if status:
    #         self.page.printToPdf(self._current_path + ".pdf")
    #     else:
    #         print("Failed")
    #         QtWidgets.QApplication.quit()

    # def handle_print_finished(self):
    #     if not self._fetch_next():
    #         QtWidgets.QApplication.quit()
