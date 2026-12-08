import sys
from PyQt5.QtWidgets import QApplication
from ui.main_window import EpiReasonerApp

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setApplicationName('EpiReasoner')
    app.setOrganizationName('EpiReasoner')
    window = EpiReasonerApp()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()