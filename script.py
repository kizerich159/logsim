import sys
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QToolBar, QLabel, QTableWidget,
                             QTableWidgetItem, QMenu, QGraphicsView, QGraphicsScene,
                             QGraphicsItem, QGraphicsLineItem, QDialog, QPushButton,
                             QDialogButtonBox, QButtonGroup, QRadioButton,
                             QGraphicsPathItem, QToolButton, QSizePolicy)
from PyQt6.QtCore import Qt, QPointF, QLineF, QRectF
from PyQt6.QtGui import (QPainter, QPen, QBrush, QColor, QPainterPath,
                         QDrag, QPixmap, QCursor, QAction, QIcon,
                         QMouseEvent, QKeyEvent)
from PyQt6.QtCore import pyqtSignal, QMimeData


class LogicGate:
    """Класс для представления логического элемента"""

    def __init__(self, gate_type, x, y):
        self.gate_type = gate_type
        self.x = x
        self.y = y
        self.width = 60
        self.height = 40
        self.inputs = []
        self.outputs = []
        self.value = None

        # Определяем количество входов и выходов в зависимости от типа элемента
        if gate_type == "input":
            self.inputs = []
            self.outputs = [QPointF(self.width, self.height / 2)]
            self.value = 0  # По умолчанию 0
        elif gate_type == "output":
            self.inputs = [QPointF(0, self.height / 2)]
            self.outputs = []
        elif gate_type == "not":
            self.inputs = [QPointF(0, self.height / 2)]
            self.outputs = [QPointF(self.width, self.height / 2)]
        else:  # Двухвходовые элементы
            self.inputs = [QPointF(0, self.height / 3), QPointF(0, 2 * self.height / 3)]
            self.outputs = [QPointF(self.width, self.height / 2)]

    def compute(self, input_values):
        """Вычисление выходного значения на основе входов"""
        if self.gate_type == "input":
            return self.value

        if self.gate_type == "output":
            return input_values[0] if input_values else 0

        if self.gate_type == "and":
            return 1 if all(input_values) else 0
        elif self.gate_type == "nand":
            return 0 if all(input_values) else 1
        elif self.gate_type == "or":
            return 1 if any(input_values) else 0
        elif self.gate_type == "nor":
            return 0 if any(input_values) else 1
        elif self.gate_type == "xor":
            return 1 if sum(input_values) == 1 else 0
        elif self.gate_type == "xnor":
            return 1 if sum(input_values) != 1 else 0
        elif self.gate_type == "not":
            return 0 if input_values[0] else 1

        return 0

    def get_global_input_pos(self, index):
        """Получить глобальную позицию входа"""
        return QPointF(self.x + self.inputs[index].x(), self.y + self.inputs[index].y())

    def get_global_output_pos(self, index):
        """Получить глобальную позицию выхода"""
        return QPointF(self.x + self.outputs[index].x(), self.y + self.outputs[index].y())

    def contains_point(self, point):
        """Проверка, содержит ли элемент точку"""
        return (self.x <= point.x() <= self.x + self.width and
                self.y <= point.y() <= self.y + self.height)


class Wire:
    """Класс для представления провода"""

    def __init__(self, start_gate, start_output, end_gate, end_input):
        self.start_gate = start_gate
        self.start_output = start_output
        self.end_gate = end_gate
        self.end_input = end_input
        self.points = []  # Точки излома провода

    def add_point(self, point):
        """Добавить точку излома"""
        self.points.append(point)

    def get_path(self):
        """Получить путь провода для отрисовки"""
        path = QPainterPath()

        # Начальная точка - выход стартового элемента
        start_pos = self.start_gate.get_global_output_pos(self.start_output)
        path.moveTo(start_pos)

        # Промежуточные точки
        for point in self.points:
            path.lineTo(point)

        # Конечная точка - вход конечного элемента
        end_pos = self.end_gate.get_global_input_pos(self.end_input)
        path.lineTo(end_pos)

        return path


class GateGraphicsItem(QGraphicsItem):
    """Графическое представление логического элемента"""

    def __init__(self, gate, scene):
        super().__init__()
        self.gate = gate
        self.scene = scene
        self.setPos(gate.x, gate.y)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)

    def boundingRect(self):
        return QRectF(0, 0, self.gate.width, self.gate.height)

    def paint(self, painter, option, widget):
        # Рисуем прямоугольник элемента
        painter.setPen(QPen(Qt.GlobalColor.black, 2))

        if self.gate.gate_type == "input":
            painter.setBrush(QBrush(QColor(200, 255, 200)))  # Светло-зеленый
        elif self.gate.gate_type == "output":
            painter.setBrush(QBrush(QColor(255, 200, 200)))  # Светло-красный
        else:
            painter.setBrush(QBrush(QColor(240, 240, 240)))  # Светло-серый

        painter.drawRect(0, 0, self.gate.width, self.gate.height)

        # Рисуем текст с названием элемента
        painter.drawText(QRectF(0, 0, self.gate.width, self.gate.height),
                         Qt.AlignmentFlag.AlignCenter,
                         self.gate.gate_type.upper())

        # Рисуем точки подключения
        painter.setPen(QPen(Qt.GlobalColor.green, 6))
        for output in self.gate.outputs:
            painter.drawPoint(output)

        painter.setPen(QPen(Qt.GlobalColor.red, 6))
        for input_point in self.gate.inputs:
            painter.drawPoint(input_point)

        # Для input отображаем текущее значение
        if self.gate.gate_type == "input":
            value_color = Qt.GlobalColor.red if self.gate.value else Qt.GlobalColor.black
            painter.setPen(QPen(value_color, 2))
            value_text = "1" if self.gate.value else "0"
            painter.drawText(QRectF(5, 5, 15, 15),
                             Qt.AlignmentFlag.AlignCenter, value_text)

    def mouseMoveEvent(self, event):
        """Обработка перемещения элемента"""
        if self.scene.app.mode == "move":
            super().mouseMoveEvent(event)
            # Обновляем позицию в модели
            self.gate.x = self.pos().x()
            self.gate.y = self.pos().y()
            self.scene.update_wires()
            self.scene.app.update_truth_table()


class InputValueDialog(QDialog):
    """Диалог для установки значения Input"""

    def __init__(self, current_value, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Установить значение Input")
        self.setModal(True)

        layout = QVBoxLayout()

        self.radio_group = QButtonGroup(self)

        radio0 = QRadioButton("0 (Ложь)")
        radio1 = QRadioButton("1 (Истина)")

        self.radio_group.addButton(radio0, 0)
        self.radio_group.addButton(radio1, 1)

        if current_value == 1:
            radio1.setChecked(True)
        else:
            radio0.setChecked(True)

        layout.addWidget(radio0)
        layout.addWidget(radio1)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)
        self.setLayout(layout)

    def get_value(self):
        return self.radio_group.checkedId()


class CircuitScene(QGraphicsScene):
    """Сцена для отрисовки схемы"""

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.gates = []
        self.wires = []
        self.current_wire = None
        self.wire_start_gate = None
        self.wire_start_output = None
        self.temp_wire_points = []
        self.temp_line_items = []

    def add_gate(self, gate_type, pos):
        """Добавить элемент на схему"""
        gate = LogicGate(gate_type, pos.x(), pos.y())
        self.gates.append(gate)
        gate_item = GateGraphicsItem(gate, self)
        self.addItem(gate_item)
        self.app.update_truth_table()
        return gate_item

    def remove_gate(self, gate):
        """Удалить элемент со схемы"""
        # Удаляем связанные провода
        wires_to_remove = []
        for wire in self.wires:
            if wire.start_gate == gate or wire.end_gate == gate:
                wires_to_remove.append(wire)

        for wire in wires_to_remove:
            self.wires.remove(wire)

        self.gates.remove(gate)

        # Удаляем графический элемент
        for item in self.items():
            if isinstance(item, GateGraphicsItem) and item.gate == gate:
                self.removeItem(item)
                break

        self.update_wires()
        self.app.update_truth_table()

    def start_wire(self, gate, output_index):
        """Начать прокладку провода"""
        if self.app.mode == "wire":
            self.current_wire = []
            self.wire_start_gate = gate
            self.wire_start_output = output_index
            start_pos = gate.get_global_output_pos(output_index)
            self.current_wire.append(start_pos)
            self.temp_wire_points = [start_pos]

    def add_wire_point(self, point):
        """Добавить точку излома провода с перпендикулярными сегментами"""
        if self.current_wire is not None and self.temp_wire_points:
            last_point = self.temp_wire_points[-1]

            # Создаем перпендикулярные сегменты
            # Сначала двигаемся по X, потом по Y (или наоборот)
            intermediate_x = QPointF(point.x(), last_point.y())
            intermediate_y = QPointF(point.x(), point.y())

            # Добавляем промежуточные точки для создания перпендикулярных сегментов
            if last_point != intermediate_x:
                self.temp_wire_points.append(intermediate_x)
            if intermediate_x != intermediate_y:
                self.temp_wire_points.append(intermediate_y)

            self.update_temp_wire()

    def update_temp_wire(self):
        """Обновить отображение временного провода"""
        # Удаляем старые временные линии
        for item in self.temp_line_items:
            self.removeItem(item)
        self.temp_line_items.clear()

        # Рисуем новые временные линии
        if len(self.temp_wire_points) > 1:
            for i in range(len(self.temp_wire_points) - 1):
                line = QGraphicsLineItem(QLineF(self.temp_wire_points[i], self.temp_wire_points[i + 1]))
                line.setPen(QPen(Qt.GlobalColor.blue, 2, Qt.PenStyle.DashLine))
                self.addItem(line)
                self.temp_line_items.append(line)

    def complete_wire(self, gate, input_index):
        """Завершить прокладку провода"""
        if (self.current_wire is not None and
                self.wire_start_gate is not None and
                gate != self.wire_start_gate):

            end_pos = gate.get_global_input_pos(input_index)
            last_point = self.temp_wire_points[-1] if self.temp_wire_points else self.current_wire[0]

            # Добавляем перпендикулярные сегменты до конечной точки
            if last_point != end_pos:
                intermediate_x = QPointF(end_pos.x(), last_point.y())
                intermediate_y = QPointF(end_pos.x(), end_pos.y())

                if last_point != intermediate_x:
                    self.temp_wire_points.append(intermediate_x)
                if intermediate_x != intermediate_y:
                    self.temp_wire_points.append(intermediate_y)

            # Создаем постоянный провод
            wire = Wire(self.wire_start_gate, self.wire_start_output, gate, input_index)
            # Пропускаем первую точку (она уже есть в gates)
            for point in self.temp_wire_points[1:]:
                wire.add_point(point)

            self.wires.append(wire)
            self.update_wires()
            self.app.update_truth_table()

        self.cancel_wire()

    def cancel_wire(self):
        """Отменить прокладку провода"""
        # Удаляем временные линии
        for item in self.temp_line_items:
            self.removeItem(item)
        self.temp_line_items.clear()

        self.current_wire = None
        self.wire_start_gate = None
        self.wire_start_output = None
        self.temp_wire_points = []

    def update_wires(self):
        """Обновить отображение проводов"""
        # Удаляем старые линии
        for item in self.items():
            if isinstance(item, QGraphicsLineItem) or isinstance(item, QGraphicsPathItem):
                self.removeItem(item)

        # Рисуем провода
        for wire in self.wires:
            path = wire.get_path()
            line_item = QGraphicsPathItem(path)
            line_item.setPen(QPen(Qt.GlobalColor.blue, 2))
            self.addItem(line_item)

    def evaluate_circuit(self, input_values):
        """Вычислить значения на выходах схемы"""
        # Создаем словарь для хранения значений элементов
        values = {}

        # Инициализируем входные значения
        input_gates = [gate for gate in self.gates if gate.gate_type == "input"]
        input_gates.sort(key=lambda g: (g.y, g.x))  # Сортируем для детерминированного порядка
        for i, gate in enumerate(input_gates):
            if i < len(input_values):
                gate.value = input_values[i]
                values[gate] = gate.value

        # Вычисляем значения остальных элементов (простой проход)
        changed = True
        iterations = 0
        while changed and iterations < 100:  # Защита от бесконечного цикла
            changed = False
            iterations += 1

            for gate in self.gates:
                if gate in values:
                    continue

                # Собираем входные значения
                gate_inputs = []
                all_inputs_ready = True

                # Находим все провода, подключенные к входам этого элемента
                for wire in self.wires:
                    if wire.end_gate == gate:
                        if wire.start_gate in values:
                            gate_inputs.append(values[wire.start_gate])
                        else:
                            all_inputs_ready = False
                            break

                if all_inputs_ready and len(gate_inputs) == len(gate.inputs):
                    values[gate] = gate.compute(gate_inputs)
                    changed = True

        # Собираем выходные значения
        output_gates = [gate for gate in self.gates if gate.gate_type == "output"]
        output_gates.sort(key=lambda g: (g.y, g.x))  # Сортируем для детерминированного порядка
        output_values = []
        for gate in output_gates:
            output_values.append(values.get(gate, 0))

        return output_values

    def mousePressEvent(self, event):
        """Обработка кликов мыши на сцене"""
        pos = event.scenePos()

        if event.button() == Qt.MouseButton.LeftButton:
            # Проверяем, кликнули ли на точку подключения
            for gate in self.gates:
                # Проверяем выходы
                for i, output in enumerate(gate.outputs):
                    output_pos = gate.get_global_output_pos(i)
                    if (output_pos - pos).manhattanLength() < 10:
                        if self.app.mode == "wire":
                            self.start_wire(gate, i)
                        return

                # Проверяем входы
                for i, input_point in enumerate(gate.inputs):
                    input_pos = gate.get_global_input_pos(i)
                    if (input_pos - pos).manhattanLength() < 10:
                        if self.app.mode == "wire" and self.current_wire is not None:
                            self.complete_wire(gate, i)
                        return

            # Если кликнули на пустое место в режиме проводки, добавляем точку излома
            if self.app.mode == "wire" and self.current_wire is not None:
                self.add_wire_point(pos)

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        """Обработка движения мыши для временной линии"""
        if self.current_wire is not None and self.temp_wire_points:
            pos = event.scenePos()

            # Обновляем последнюю точку для предварительного просмотра
            if len(self.temp_wire_points) > 0:
                last_fixed_point = self.temp_wire_points[-1]

                # Создаем перпендикулярный предварительный просмотр
                preview_points = []

                # Первый сегмент - горизонтальный
                intermediate_x = QPointF(pos.x(), last_fixed_point.y())
                # Второй сегмент - вертикальный
                intermediate_y = QPointF(pos.x(), pos.y())

                if last_fixed_point != intermediate_x:
                    preview_points.append(intermediate_x)
                if intermediate_x != intermediate_y:
                    preview_points.append(intermediate_y)

                # Обновляем временное отображение
                self.update_temp_wire_preview(preview_points)

        super().mouseMoveEvent(event)

    def update_temp_wire_preview(self, preview_points):
        """Обновить предварительный просмотр временного провода"""
        # Удаляем старые временные линии предварительного просмотра
        preview_items = [item for item in self.temp_line_items if getattr(item, '_is_preview', False)]
        for item in preview_items:
            self.removeItem(item)
            self.temp_line_items.remove(item)

        # Рисуем фиксированные сегменты
        if len(self.temp_wire_points) > 1:
            for i in range(len(self.temp_wire_points) - 1):
                if not any(item for item in self.temp_line_items if
                           isinstance(item, QGraphicsLineItem) and item.line() == QLineF(self.temp_wire_points[i],
                                                                                         self.temp_wire_points[i + 1])):
                    line = QGraphicsLineItem(QLineF(self.temp_wire_points[i], self.temp_wire_points[i + 1]))
                    line.setPen(QPen(Qt.GlobalColor.blue, 2, Qt.PenStyle.DashLine))
                    self.addItem(line)
                    self.temp_line_items.append(line)

        # Рисуем сегменты предварительного просмотра
        if self.temp_wire_points and preview_points:
            points = [self.temp_wire_points[-1]] + preview_points

            for i in range(len(points) - 1):
                line = QGraphicsLineItem(QLineF(points[i], points[i + 1]))
                line.setPen(QPen(Qt.GlobalColor.gray, 2, Qt.PenStyle.DotLine))
                line._is_preview = True
                self.addItem(line)
                self.temp_line_items.append(line)

    def keyPressEvent(self, event):
        """Обработка нажатия клавиш"""
        if event.key() == Qt.Key.Key_Escape:
            self.cancel_wire()
        super().keyPressEvent(event)


class PaletteWidget(QWidget):
    """Виджет палитры элементов"""
    item_selected = pyqtSignal(str)

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.selected_gate = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # Заголовок
        title = QLabel("Палитра элементов")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-weight: bold; margin: 10px;")
        layout.addWidget(title)

        # Список доступных элементов
        elements = [
            ("input", "Вход"),
            ("output", "Выход"),
            ("and", "AND"),
            ("nand", "NAND"),
            ("or", "OR"),
            ("nor", "NOR"),
            ("xor", "XOR"),
            ("xnor", "XNOR"),
            ("not", "NOT")
        ]

        for element_type, element_name in elements:
            btn = QToolButton()
            btn.setText(element_name)
            btn.setFixedSize(100, 50)
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.clicked.connect(lambda checked, et=element_type: self.on_gate_selected(et))
            layout.addWidget(btn)

        layout.addStretch()
        self.setLayout(layout)
        self.setFixedWidth(120)

    def on_gate_selected(self, gate_type):
        """Обработка выбора элемента из палитры"""
        self.selected_gate = gate_type
        # Устанавливаем курсор в виде крестика для индикации размещения
        self.app.setCursor(QCursor(Qt.CursorShape.CrossCursor))


class LogicCircuitApp(QMainWindow):
    """Главное окно приложения"""

    def __init__(self):
        super().__init__()
        self.mode = "move"  # Режим: "move" или "wire"
        self.dragging_gate = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Визуальный редактор цифровых логических схем")
        self.setGeometry(100, 100, 1400, 800)

        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Основной layout
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)

        # Палитра элементов слева
        self.palette = PaletteWidget(self)
        self.palette.item_selected.connect(self.on_gate_selected)
        main_layout.addWidget(self.palette)

        # Центральная область - рабочее пространство
        center_widget = QWidget()
        center_layout = QVBoxLayout()
        center_widget.setLayout(center_layout)

        # Панель инструментов
        toolbar = QToolBar()
        toolbar.setMovable(False)

        self.move_action = QAction("📋 Перемещение", self)
        self.move_action.setCheckable(True)
        self.move_action.setChecked(True)
        self.move_action.triggered.connect(self.set_move_mode)

        self.wire_action = QAction("🔌 Проводка", self)
        self.wire_action.setCheckable(True)
        self.wire_action.triggered.connect(self.set_wire_mode)

        toolbar.addAction(self.move_action)
        toolbar.addAction(self.wire_action)
        toolbar.addSeparator()

        # Информационная метка
        self.info_label = QLabel("Режим: Перемещение")
        toolbar.addWidget(self.info_label)

        center_layout.addWidget(toolbar)

        # Рабочая область
        self.scene = CircuitScene(self)
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.view.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.view.setAcceptDrops(True)

        # Устанавливаем обработчики событий для view
        self.view.viewport().installEventFilter(self)

        center_layout.addWidget(self.view)

        main_layout.addWidget(center_widget, 1)

        # Таблица истинности справа
        truth_table_widget = QWidget()
        truth_table_layout = QVBoxLayout()
        truth_table_widget.setLayout(truth_table_layout)

        truth_table_label = QLabel("Таблица истинности")
        truth_table_label.setStyleSheet("font-weight: bold; margin: 5px;")
        truth_table_layout.addWidget(truth_table_label)

        self.truth_table = QTableWidget()
        truth_table_layout.addWidget(self.truth_table)

        truth_table_widget.setFixedWidth(400)
        main_layout.addWidget(truth_table_widget)

        # Настройка контекстного меню
        self.view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.view.customContextMenuRequested.connect(self.show_context_menu)

    def eventFilter(self, obj, event):
        """Обработка событий для размещения элементов"""
        if obj is self.view.viewport() and event.type() == QMouseEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton and self.palette.selected_gate:
                # Преобразуем координаты в координаты сцены
                scene_pos = self.view.mapToScene(event.pos())
                self.scene.add_gate(self.palette.selected_gate, scene_pos)
                return True

        return super().eventFilter(obj, event)

    def on_gate_selected(self, gate_type):
        """Обработка выбора элемента из палитры"""
        self.palette.selected_gate = gate_type

    def set_move_mode(self):
        """Установить режим перемещения"""
        self.mode = "move"
        self.move_action.setChecked(True)
        self.wire_action.setChecked(False)
        self.view.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.scene.cancel_wire()
        self.info_label.setText("Режим: Перемещение")
        self.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
        self.palette.selected_gate = None

        # Сбрасываем выделение кнопок в палитре
        for child in self.palette.findChildren(QToolButton):
            child.setChecked(False)

    def set_wire_mode(self):
        """Установить режим проводки"""
        self.mode = "wire"
        self.wire_action.setChecked(True)
        self.move_action.setChecked(False)
        self.view.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.info_label.setText("Режим: Проводка")
        self.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
        self.palette.selected_gate = None

        # Сбрасываем выделение кнопок в палитре
        for child in self.palette.findChildren(QToolButton):
            child.setChecked(False)

    def show_context_menu(self, pos):
        """Показать контекстное меню"""
        global_pos = self.view.mapToGlobal(pos)
        scene_pos = self.view.mapToScene(pos)

        # Проверяем, кликнули ли на элемент
        clicked_item = None
        for item in self.scene.items(scene_pos):
            if isinstance(item, GateGraphicsItem):
                clicked_item = item
                break

        if clicked_item:
            menu = QMenu(self)

            if clicked_item.gate.gate_type == "input":
                set_value_action = menu.addAction("Установить значение")
                delete_action = menu.addAction("Удалить")

                action = menu.exec(global_pos)

                if action == set_value_action:
                    self.set_input_value(clicked_item.gate)
                elif action == delete_action:
                    self.scene.remove_gate(clicked_item.gate)
            else:
                delete_action = menu.addAction("Удалить")

                action = menu.exec(global_pos)

                if action == delete_action:
                    self.scene.remove_gate(clicked_item.gate)

    def set_input_value(self, gate):
        """Установить значение для Input элемента"""
        dialog = InputValueDialog(gate.value, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_value = dialog.get_value()
            gate.value = new_value
            self.scene.update()
            self.update_truth_table()

    def update_truth_table(self):
        """Обновить таблицу истинности"""
        # Находим все Input и Output элементы
        input_gates = [gate for gate in self.scene.gates if gate.gate_type == "input"]
        output_gates = [gate for gate in self.scene.gates if gate.gate_type == "output"]

        if not input_gates:
            self.truth_table.setRowCount(0)
            self.truth_table.setColumnCount(0)
            return

        # Генерируем все комбинации входных значений
        num_inputs = len(input_gates)
        num_rows = 2 ** num_inputs

        # Настраиваем таблицу
        self.truth_table.setRowCount(num_rows)
        self.truth_table.setColumnCount(num_inputs + len(output_gates))

        # Заголовки столбцов
        headers = []
        for i in range(num_inputs):
            headers.append(f"In{i}")
        for i in range(len(output_gates)):
            headers.append(f"Out{i}")

        self.truth_table.setHorizontalHeaderLabels(headers)

        # Заполняем таблицу
        for row in range(num_rows):
            # Генерируем комбинацию входных значений
            input_values = []
            for i in range(num_inputs):
                value = (row >> (num_inputs - 1 - i)) & 1
                input_values.append(value)

            # Вычисляем выходные значения
            output_values = self.scene.evaluate_circuit(input_values)

            # Заполняем строку таблицы
            for col in range(num_inputs):
                item = QTableWidgetItem(str(input_values[col]))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.truth_table.setItem(row, col, item)

            for col in range(len(output_gates)):
                item = QTableWidgetItem(str(output_values[col] if col < len(output_values) else 0))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.truth_table.setItem(row, num_inputs + col, item)

        # Автоматически подгоняем размер столбцов
        self.truth_table.resizeColumnsToContents()


def main():
    app = QApplication(sys.argv)

    # Создаем папку для иконок, если её нет
    if not os.path.exists("./icons"):
        os.makedirs("./icons")
        print("Создана папка ./icons/ - добавьте туда иконки элементов")

    window = LogicCircuitApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
