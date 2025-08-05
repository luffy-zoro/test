import sys
import numpy as np
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QMainWindow, QApplication, QHBoxLayout, QScrollArea, QWidget, QVBoxLayout, QMessageBox, \
    QFileDialog, QAbstractItemView
from matplotlib import pyplot as plt
from matplotlib.backends.backend_template import FigureCanvas
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.widgets import Button
from PyQt5.QtGui import QStandardItemModel, QStandardItem
from ColorRangeSelector import ColorRangeSelector
from Radar_Global_Var import Radar_Global_Var
from Radar_Read_Dzt import read_dzt_header, read_binary_data, data_grayscale
from ui.UI_Radar_Main import Ui_mainWindow


class CurveScrollArea_Left_Y(QScrollArea):
    def __init__(self, grayscale_image_direct, parent=None):
        super(CurveScrollArea_Left_Y, self).__init__(parent)
        self.grayscale_image_direct = grayscale_image_direct
        # 获取第1个维度的大小
        self.size_of_second_dimension = self.grayscale_image_direct.shape[0]

        # 创建一个 Matplotlib Figure 对象
        self.figure = Figure(figsize=(1, 7))
        self.ax = self.figure.add_subplot(111)

        # 设置坐标轴
        self.ax.set_ylim(self.size_of_second_dimension, 0)
        self.ax.tick_params(top=True, labeltop=True, bottom=False, labelbottom=False)
        self.ax.tick_params(axis='x', labelcolor='none')
        self.ax.spines['top'].set_visible(False)
        self.ax.spines['right'].set_visible(False)
        self.ax.spines['bottom'].set_visible(False)
        self.ax.spines['left'].set_visible(True)
        self.ax.yaxis.set_visible(True)
        self.ax.set_ylabel("smp", fontsize=9)
        self.ax.tick_params(axis='y', labelsize=8)

        self.figure.tight_layout()
        self.canvas = FigureCanvas(self.figure)
        # 创建一个容器 Widget，用于放置 Canvas
        self.container = QWidget()
        self.container.setLayout(QVBoxLayout())
        self.container.layout().addWidget(self.canvas)
        self.container.layout().setContentsMargins(0, 0, 0, 0)
        self.setWidget(self.container)

        # 设置滚动条
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.horizontalScrollBar().setEnabled(False)

        self.setWidgetResizable(False)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.container.setFixedWidth(self.canvas.sizeHint().width())
        self.container.setFixedHeight(self.height())


class CurveScrollArea_Left(QScrollArea):
    signal_data = pyqtSignal(object, object)

    def __init__(self, grayscale_image_direct, data, data_y, color_range_selector, parent=None):
        super(CurveScrollArea_Left, self).__init__(parent)
        self.grayscale_image_direct = grayscale_image_direct
        self.data = data
        self.data_y = data_y
        self.color_range_selector = color_range_selector
        # 获取第二个维度的大小
        self.size_of_second_dimension = self.grayscale_image_direct.shape[1]

        self.figure = Figure(figsize=(20, 7))
        self.ax = self.figure.add_subplot(111)

        # 设置坐标轴
        self.ax.invert_yaxis()
        self.ax.tick_params(top=True, labeltop=True, bottom=False, labelbottom=False)
        self.ax.tick_params(axis='x', labelsize=8)
        self.ax.get_yaxis().set_visible(False)
        self.ax.spines['bottom'].set_visible(False)
        self.ax.spines['right'].set_visible(False)
        self.ax.spines['left'].set_visible(False)
        self.figure.tight_layout()

        self.canvas = FigureCanvas(self.figure)
        self.canvas.setParent(self)
        # 创建一个容器 Widget，用于放置 Canvas
        self.container = QWidget()
        self.container.setLayout(QVBoxLayout())
        self.container.layout().addWidget(self.canvas)
        self.container.layout().setContentsMargins(0, 0, 0, 0)
        self.setWidget(self.container)

        # 设置滚动条
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setWidgetResizable(False)

        self.updata_plot()

    def updata_plot(self):
        cmap_custom = LinearSegmentedColormap.from_list('blue_white', self.color_range_selector)
        self.im = self.ax.imshow(self.grayscale_image_direct, cmap=cmap_custom, aspect='auto', animated=True)
        self.figure.canvas.mpl_connect('button_press_event', self.on_click)

    def on_click(self, event):
        if event.inaxes != self.ax:
            return
        x, y = event.xdata, event.ydata
        # row = int(np.clip(np.round(y), 0, self.data[0].shape[0] - 1))
        col = int(np.clip(np.round(x), 0, len(self.data) - 1))
        data_col = self.data[col]
        print('第几扫：', col)
        self.signal_data.emit(data_col, self.data_y[col])

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.container.setFixedWidth(self.canvas.sizeHint().width())
        self.container.setFixedHeight(self.height())


class CurveScrollArea_Right(QScrollArea):
    def __init__(self, data, y, parent=None):
        super(CurveScrollArea_Right, self).__init__(parent)
        self.data = data
        self.y = y

        # 创建一个 Matplotlib Figure 对象
        self.figure = Figure(figsize=(5, 7))
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setParent(self)

        # 创建一个容器 Widget，用于放置 Canvas
        self.container = QWidget()
        self.container.setLayout(QVBoxLayout())
        self.container.layout().addWidget(self.canvas)
        self.container.layout().setContentsMargins(0, 0, 0, 0)
        self.setWidget(self.container)

        # 设置滚动条
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setWidgetResizable(False)

        self.init_plot()

    def init_plot(self):
        # 初始化图形的设置
        ax = self.figure.add_subplot(111)
        self.line, = ax.plot([], [], lw=1)
        ax.set_xlim(-1, 1)
        ax.set_ylim(min(self.y) - 1, max(self.y) + 1)
        #
        ax.invert_yaxis()
        ax.yaxis.set_visible(False)
        ax.tick_params(top=True, labeltop=True, bottom=False, labelbottom=False)
        ax.tick_params(axis='x', labelsize=8)

        self.line.set_data((self.data - 0.5) * 2, self.y)
        self.figure.tight_layout()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.container.setFixedWidth(self.width())
        self.container.setFixedHeight(self.height())


# --------------------------------------第二页
class CurveScrollArea_Left2(QScrollArea):
    signal_data2 = pyqtSignal(object, object)

    def __init__(self, grayscale_image_direct, data, data_y, color_range_selector, parent=None):
        super(CurveScrollArea_Left2, self).__init__(parent)
        self.grayscale_image_direct = grayscale_image_direct
        self.data = data
        self.data_y = data_y
        self.color_range_selector = color_range_selector
        # 获取第二个维度的大小
        self.size_of_second_dimension = self.grayscale_image_direct.shape[1]

        # 创建一个 Matplotlib Figure 对象
        self.figure = Figure(figsize=(20, 7))
        self.ax = self.figure.add_subplot(111)

        #
        self.ax.invert_yaxis()
        self.ax.tick_params(top=True, labeltop=True, bottom=False, labelbottom=False)
        self.ax.tick_params(axis='x', labelsize=8)
        self.ax.get_yaxis().set_visible(False)
        self.ax.spines['bottom'].set_visible(False)
        self.ax.spines['right'].set_visible(False)
        self.ax.spines['left'].set_visible(False)

        self.figure.tight_layout()
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setParent(self)
        # 创建一个容器 Widget，用于放置 Canvas
        self.container = QWidget()
        self.container.setLayout(QVBoxLayout())
        self.container.layout().addWidget(self.canvas)
        self.container.layout().setContentsMargins(0, 0, 0, 0)
        self.setWidget(self.container)

        # 设置滚动条
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setWidgetResizable(False)

        self.updata_plot()

    def updata_plot(self):
        cmap_custom = LinearSegmentedColormap.from_list('blue_white', self.color_range_selector)
        self.im = self.ax.imshow(self.grayscale_image_direct, cmap=cmap_custom, aspect='auto', animated=True)
        self.figure.canvas.mpl_connect('button_press_event', self.on_click)

    def on_click(self, event):
        if event.inaxes != self.ax:
            return
        x, y = event.xdata, event.ydata
        row = int(np.clip(np.round(y), 0, self.data[0].shape[0] - 1))
        col = int(np.clip(np.round(x), 0, len(self.data) - 1))
        data_col_2 = self.data[col]
        print('第几扫：', col)
        self.signal_data2.emit(data_col_2, self.data_y[col])

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.container.setFixedWidth(self.canvas.sizeHint().width())
        self.container.setFixedHeight(self.height())


class CurveScrollArea_Time(QScrollArea):
    signal_data_new = pyqtSignal(object)

    def __init__(self, x, y, parent=None):
        super(CurveScrollArea_Time, self).__init__(parent)
        self.x = x
        self.y = y
        self.dy = 0
        self.offset_0 = 0
        self.flag = False

        # 创建一个 Matplotlib Figure 对象
        self.figure = Figure(figsize=(6, 10))
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setParent(self)

        # 创建一个容器 Widget，用于放置 Canvas
        self.container = QWidget()
        self.container.setLayout(QVBoxLayout())
        self.container.layout().addWidget(self.canvas)
        self.container.layout().setContentsMargins(0, 0, 0, 0)
        self.setWidget(self.container)

        # 设置滚动条
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.init_plot()

    def init_plot(self):
        # 初始化图形的设置
        self.ax = self.figure.add_subplot(111)
        self.line, = self.ax.plot((self.x - 0.5) * 2, self.y, lw=1, picker=10)

        self.offset = 0
        self.negative_records_x = []
        self.negative_records_y = []
        self.negative_records_index = []

        self.press = None
        self.ax.figure.canvas.mpl_connect('pick_event', self.on_pick)
        self.ax.figure.canvas.mpl_connect('motion_notify_event', self.on_motion)
        self.ax.figure.canvas.mpl_connect('button_release_event', self.on_release)

        self.button_ax_sure = self.figure.add_axes([0.2, 0.03, 0.2, 0.075])  # 左边距10%，下边距5%，宽度20%，高度7.5%
        self.button_sure = Button(self.button_ax_sure, '确定')
        self.button_sure.on_clicked(self.show_offset_sure)

        self.button_ax_reset = self.figure.add_axes([0.6, 0.03, 0.2, 0.075])
        self.button_reset = Button(self.button_ax_reset, '还原')
        self.button_reset.on_clicked(self.show_offset_reset)

        self.ax.set_xlim(-1, 1)
        self.ax.set_ylim(min(self.y) - 1, max(self.y) + 1)
        #
        self.ax.invert_yaxis()
        self.ax.yaxis.set_visible(False)
        self.ax.tick_params(top=True, labeltop=True, bottom=False, labelbottom=False)
        self.ax.tick_params(axis='x', labelsize=8)

    def on_pick(self, event):
        if event.artist == self.line:
            self.press = event.mouseevent.ydata
            self.initial_y = self.line.get_ydata()

    def on_motion(self, event):
        if self.press is None: return
        if event.inaxes != self.ax: return
        # 计算相对于y=0的偏移量
        self.offset = event.ydata
        print('press：', self.press)
        print('offset：', self.offset)

        self.dy = self.offset - self.press
        print('相对偏移量,', self.dy)
        offset_y = [i + self.dy for i in self.initial_y]

        self.line.set_ydata(offset_y)
        self.ax.figure.canvas.draw()

        self.flag = True

    def on_release(self, event):
        self.press = None
        # 当前垂直偏移量
        if self.flag:
            self.offset_0 = self.dy + self.offset_0
            print(f"当前垂直偏移量(相对于y=0): {self.offset_0:.2f}")
            result = [i + self.offset_0 for i in self.y]
            # 同步更新数据记录
            self.negative_records_x = []
            self.negative_records_y = []
            self.negative_records_index = []
            for i in range(len(result)):
                # 保留大于0的数据
                if result[i] > 0:
                    self.negative_records_x.append(self.x[i])
                    self.negative_records_y.append(result[i])
                    self.negative_records_index.append(i)
            print(self.negative_records_y)
            print(self.negative_records_index)
            self.flag = False

    def show_offset_sure(self, event):
        if self.negative_records_index != []:
            self.signal_data_new.emit(self.negative_records_index)

    def show_offset_reset(self, event):
        pass

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.container.setFixedWidth(self.width())
        self.container.setFixedHeight(self.height())


class Radar_Deal_Main_window(QMainWindow, Ui_mainWindow):

    def __init__(self, parent=None):
        super(Radar_Deal_Main_window, self).__init__(parent)
        self.setupUi(self)
        self.waveforms = [0]
        self.y = [0]
        self.new_data_index = None
        self.initUI()

    def initUI(self):
        self.init_page1()

        # Page2 ----------------------------------------------------------------
        self.init_page2()

    def init_page1(self):
        # 打开雷达数据
        self.pushButton_open.clicked.connect(self.add_cruve)

        self.frame_left_1.setMaximumWidth(0)
        self.frame_right_1.setMaximumWidth(0)

        # 显示属性
        self.pushButton_detail.setCheckable(True)
        self.pushButton_detail.clicked.connect(self.add_detail)
        self.pushButton_detail.toggled.connect(self.detail_toggle_visibility)

        # 显示扫描线
        self.pushButton_curve.setCheckable(True)
        self.pushButton_curve.toggled.connect(self.curve_toggle_visibility)

        self.pushButton_curve.clicked.connect(
            lambda: self.add_curve_right(self.waveforms[0], self.y[0])
        )

        # 打点
        self.frame_bottom_1.setMaximumHeight(0)
        self.pushButton_data.setCheckable(True)
        self.pushButton_data.toggled.connect(self.data_toggle_visibility)
        self.pushButton_data.clicked.connect(self.add_data)
        self.pushButton_scan_data.clicked.connect(self.show_scan_data)

        # 渐变条选项
        self.init_color()

    def init_page2(self):
        self.frame_right_2.setMaximumWidth(0)
        self.tabWidget.currentChanged.connect(self.on_tab_changed)

        # 时间零点
        self.pushButton_time.setCheckable(True)
        self.pushButton_time.toggled.connect(self.time_toggle_visibility)
        self.pushButton_time.clicked.connect(
            lambda: self.add_curve_right(self.waveforms[0], self.y[0])
        )

        # FIR
        # --------------------------

    def show_scan_data(self):
        pass

    def get_selected_biao(self, item):
        row_num = item.row()
        if self.model_record.item(row_num, 0).checkState() == Qt.Checked:
            self.left_rows.append(row_num)
        else:
            if row_num in self.left_rows:
                self.left_rows.remove(row_num)

    def get_time_string(self):
        return f"{self.hours:02d}:{self.minutes:02d}:{self.seconds:02d}.{self.percent_seconds:02d}"

    def add_data(self):
        try:
            if Radar_Global_Var.pushButton_data_flag:
                self.frame_bottom_1.setMaximumHeight(450)
            else:
                self.frame_bottom_1.setMaximumHeight(0)
        except:
            QMessageBox.information(self, 'Message', '请检查dzt文件!', QMessageBox.Ok)

    def on_tab_changed(self, index):
        print(f"切换到索引 {index}")
        if index == 0:
            Radar_Global_Var.page_index = 0
        if index == 1:
            Radar_Global_Var.page_index = 1
            if self.waveforms != [0]:
                # 绘制曲线
                color_range_selector = ['#000000', '#ffffff']
                self.add_curve_mid(self.grayscale_values, color_range_selector)

    def add_detail(self):
        try:
            if Radar_Global_Var.pushButton_detail_flag:
                self.frame_left_1.setMaximumWidth(370)
            else:
                self.frame_left_1.setMaximumWidth(0)
        except:
            QMessageBox.information(self, 'Message', '请检查dzt文件!', QMessageBox.Ok)

    def init_color(self):
        selector = ColorRangeSelector()
        selector.rangeSelected.connect(self.show_selected_range)
        self.frame_menu1.layout().insertWidget(4, selector)

    def show_selected_range(self, start, end):
        color_range_selector = [start.name(), end.name()]
        self.clear_frame(self.frame_mid_1.layout())
        QWidget().setLayout(self.frame_mid_1.layout())
        self.add_curve_mid(self.grayscale_values, color_range_selector)

    # 根据按钮状态切换控件
    def time_toggle_visibility(self, checked):
        # 按钮样式
        if checked:
            Radar_Global_Var.pushButton_time_flag = True
            self.pushButton_time.setStyleSheet("background: lightgreen")
        else:
            Radar_Global_Var.pushButton_time_flag = False
            self.pushButton_time.setStyleSheet("background: none")

    # 根据按钮状态切换控件
    def detail_toggle_visibility(self, checked):
        # 按钮样式
        if checked:
            Radar_Global_Var.pushButton_detail_flag = True
            self.pushButton_detail.setStyleSheet("background: lightgreen")
        else:
            Radar_Global_Var.pushButton_detail_flag = False
            self.pushButton_detail.setStyleSheet("background: none")

    # 根据按钮状态切换控件
    def curve_toggle_visibility(self, checked):
        # 按钮样式
        if checked:
            Radar_Global_Var.pushButton_curve_flag = True
            self.pushButton_curve.setStyleSheet("background: lightgreen")
        else:
            Radar_Global_Var.pushButton_curve_flag = False
            self.pushButton_curve.setStyleSheet("background: none")

    # 根据按钮状态切换控件
    def data_toggle_visibility(self, checked):
        # 按钮样式
        if checked:
            Radar_Global_Var.pushButton_data_flag = True
            self.pushButton_data.setStyleSheet("background: lightgreen")
        else:
            Radar_Global_Var.pushButton_data_flag = False
            self.pushButton_data.setStyleSheet("background: none")

    def add_curve_right(self, data, y):
        try:
            layout_h_right = QHBoxLayout()
            layout_v_right = self.create_curve_right(data, y)
            layout_h_right.addLayout(layout_v_right)

            if Radar_Global_Var.pushButton_curve_flag:
                # ---------第一页
                if Radar_Global_Var.page_index == 0:
                    self.frame_right_1.setMaximumWidth(16777215)
                    self.frame_right_1.setLayout(layout_h_right)
            else:
                if Radar_Global_Var.page_index == 0:
                    self.frame_right_1.setMaximumWidth(0)

            # ---------第二页
            if Radar_Global_Var.pushButton_time_flag:
                if Radar_Global_Var.page_index == 1:
                    self.frame_left_2.setMaximumWidth(16777215)
                    self.frame_left_2.setLayout(layout_h_right)
            else:
                if Radar_Global_Var.page_index == 1:
                    self.frame_left_2.setMaximumWidth(0)
        except:
            QMessageBox.information(self, 'Message', '请检查dzt文件!', QMessageBox.Ok)

    # ----------------------------------------右侧曲线
    def create_curve_right(self, waveforms, y):
        layout_v_right = QVBoxLayout()

        # ---------第一页
        if Radar_Global_Var.page_index == 0:
            curve_scroll_area = CurveScrollArea_Right(waveforms, y)
            curve_scroll_area.setStyleSheet("QScrollArea {"
                                            "  background-color: white;"
                                            "}")
            curve_scroll_area.setAlignment(Qt.AlignCenter)
            layout_v_right.addWidget(curve_scroll_area)

        # ---------第二页
        if Radar_Global_Var.page_index == 1:
            curve_scroll_area = CurveScrollArea_Time(waveforms, y)
            curve_scroll_area.signal_data_new.connect(self.get_new_data)
            curve_scroll_area.setStyleSheet("QScrollArea {"
                                            "  background-color: white;"
                                            "}")
            curve_scroll_area.setAlignment(Qt.AlignCenter)
            layout_v_right.addWidget(curve_scroll_area)

        return layout_v_right

    def get_new_data(self, new_data_index):
        self.new_data_index = new_data_index
        new_data = list(map(lambda arr: arr[np.array(new_data_index)], self.grayscale_values))
        self.clear_frame(self.frame_mid_2.layout())
        QWidget().setLayout(self.frame_mid_2.layout())
        # 绘制曲线
        color_range_selector = ['#000000', '#ffffff']
        self.add_curve_mid(new_data, color_range_selector)

    def read_radar_data(self, dzt_file_path):
        # 读取DZT文件数据
        header_size = 1024
        file_path = dzt_file_path
        self.header_info, self.create_time = read_dzt_header(file_path, header_size)
        print(self.header_info)

        # 遍历所有顶层项目和子项目
        self.update_items()
        data = read_binary_data(file_path, self.header_info[2][0], self.header_info[2][1], header_size)
        self.waveforms = [np.array(subarray) for subarray in data]
        self.grayscale_values = data_grayscale(self.waveforms)

    def update_items(self):
        # 遍历所有顶级条目
        for i in range(self.treeWidget.topLevelItemCount()):
            top_item = self.treeWidget.topLevelItem(i)
            # 遍历子项并更新它们
            for j in range(top_item.childCount()):
                child_item = top_item.child(j)
                child_item.setText(1, f"{self.header_info[i][j]}")

    def create_curve(self, grayscale_values, color_range_selector):
        data = self.waveforms
        data_y = self.y
        if self.new_data_index != None:
            data = list(map(lambda arr: arr[np.array(self.new_data_index)], self.waveforms))
            data_y = list(map(lambda arr: arr[np.array(self.new_data_index)], self.y))

        layout_h_left = QHBoxLayout()
        grayscale_image_direct = np.hstack([gv[:, np.newaxis] for gv in grayscale_values])

        curve_scroll_area_y = CurveScrollArea_Left_Y(grayscale_image_direct)
        curve_scroll_area_y.setFixedWidth(80)
        layout_h_left.addWidget(curve_scroll_area_y, 1)

        # --------------------------------------第一页
        if Radar_Global_Var.page_index == 0:
            curve_scroll_area = CurveScrollArea_Left(grayscale_image_direct, data, data_y, color_range_selector)
            curve_scroll_area.signal_data.connect(self.handle_control)
            curve_scroll_area.setStyleSheet("QScrollArea {"
                                            "  background-color: white;"
                                            "}")

            # 将QScrollArea添加到QVBoxLayout
            layout_h_left.addWidget(curve_scroll_area, 9)
            self.scroll_bar_y = curve_scroll_area.verticalScrollBar()

        # -----------第二页
        if Radar_Global_Var.page_index == 1:
            curve_scroll_area = CurveScrollArea_Left2(grayscale_image_direct, data, data_y, color_range_selector)
            curve_scroll_area.setStyleSheet("QScrollArea {"
                                            "  background-color: white;"
                                            "}")
            curve_scroll_area.signal_data2.connect(self.handle_control2)

            # 将QScrollArea添加到QVBoxLayout
            layout_h_left.addWidget(curve_scroll_area, 9)
            self.scroll_bar_y = curve_scroll_area.verticalScrollBar()

        scroll_bar = curve_scroll_area_y.verticalScrollBar()
        self.scroll_bar_y.valueChanged.connect(scroll_bar.setValue)
        scroll_bar.valueChanged.connect(self.scroll_bar_y.setValue)

        return layout_h_left

    def handle_control(self, x, y):
        print('==========0', self.frame_right_1)
        self.clear_frame(self.frame_right_1.layout())
        QWidget().setLayout(self.frame_right_1.layout())
        self.add_curve_right(x, y)

    def handle_control2(self, x, y):
        print('==========1', self.frame_left_2)
        self.clear_frame(self.frame_left_2.layout())
        QWidget().setLayout(self.frame_left_2.layout())
        self.add_curve_right(x, y)

    #
    def add_curve_mid(self, grayscale_values, color_range_selector):
        self.layout_h_left = QHBoxLayout()
        layout_v_left = self.create_curve(grayscale_values, color_range_selector)
        self.layout_h_left.addLayout(layout_v_left)

        # 加入整个窗口布局中
        if Radar_Global_Var.page_index == 0:
            self.frame_mid_1.setLayout(self.layout_h_left)
        if Radar_Global_Var.page_index == 1:
            self.frame_mid_2.setLayout(self.layout_h_left)

    def change_data(self):
        new_data = []
        dt = self.header_info[3][2] / self.header_info[2][0]

        for i in range(self.header_info[2][0]):
            temp_data = (i + 1) * dt
            new_data.append(temp_data)
        return new_data

    def add_cruve(self):
        try:
            self.dzt_file_path, _ = QFileDialog.getOpenFileName(self, '打开文件', '',
                                                                'dzt files (*.dzt *.DZT)')
            if self.dzt_file_path:
                self.read_radar_data(self.dzt_file_path)

                # 对数据体中的数据进行转换
                new_data = self.change_data()
                self.y = [np.array(new_data)] * len(self.waveforms)

                # 绘制曲线
                color_range_selector = ['#000000', '#ffffff']
                self.add_curve_mid(self.grayscale_values, color_range_selector)
            else:
                pass
        except:
            QMessageBox.information(self, 'Message', '请检查dzt文件路径!', QMessageBox.Ok)

    def clear_frame(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
            else:
                sublayout = item.layout()
                if sublayout:
                    self.clear_frame(sublayout)


if __name__ == '__main__':
    plt.rcParams['font.family'] = 'SimHei'
    plt.rcParams['axes.unicode_minus'] = False

    # 实例化，传参
    app = QApplication(sys.argv)

    My_Main_window = Radar_Deal_Main_window()

    # 创建窗口
    My_Main_window.show()

    # 进入程序的主循环
    sys.exit(app.exec_())
