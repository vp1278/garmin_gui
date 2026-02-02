from PyQt5.QtWidgets import QMainWindow, QApplication, QLabel, QPushButton, QTabWidget, QWidget, QScrollBar, QListWidget, QMenuBar, QMenu, QAction, QStatusBar, QRadioButton, QVBoxLayout, QCheckBox
import pyqtgraph as pg
from pyqtgraph import PlotWidget
from PyQt5 import uic, QtWidgets, QtCore, QtWebEngineWidgets
import sys
import fitdecode
import datetime
import pandas as pd
import folium
from folium.plugins import HeatMap
import matplotlib.pyplot as plt
import numpy
from matplotlib.backends.backend_qt5agg import (NavigationToolbar2QT as NavigationToolbar)
import branca
import platform
import ctypes
from datetime import timedelta
import numpy as np
import os
from PyQt5.QtWebEngineWidgets import QWebEngineView
import io
import math


if platform.system()=='Windows' and int(platform.release()) >= 8:   
    ctypes.windll.shcore.SetProcessDpiAwareness(True)

#add names of files to listBox
#when file in listBox is selected, show activity button
class UI(QMainWindow):
    def __init__(self):
        super(UI, self).__init__()

        #Load UI File

        uic.loadUi("edgeGUI.ui", self)

        #Define widgets
        
        self.allActivitiesList = self.findChild(QListWidget, 'mainAllActivities')
        self.mainUpdateButton = self.findChild(QPushButton, 'mainUpdateButton')
        self.mainShowActivityButton = self.findChild(QPushButton, 'mainShowActivityButton')
        self.mainRefreshButton = self.findChild(QPushButton, 'mainRefreshButton')
        self.activityGraphFrame = self.findChild(PlotWidget, 'activityGraph')
        self.activityMapFrame = self.findChild(QVBoxLayout, 'activityMapLayout')
        
        #Activity Buttons
        self.activitySpeedPlotButton = self.findChild(QCheckBox, 'activitySpeedCheck')
        self.activityHeartRatePlotButton = self.findChild(QCheckBox, 'activityHeartRateCheck')
        self.activityAltitudePlotButton = self.findChild(QCheckBox, 'activityAltitudeCheck')
        self.activityCadencePlotButton = self.findChild(QCheckBox, 'activityCadenceCheck')

        self.activityNormalMapButton = self.findChild(QRadioButton, 'activityNormalRadio')
        self.activitySpeedMapButton = self.findChild(QRadioButton, 'activitySpeedRadio')
        self.activityCadenceMapButton = self.findChild(QRadioButton, 'activityCadenceRadio')
        self.activityHeartRateMapButton = self.findChild(QRadioButton, 'activityHeartRateRadio')
        self.activityAltitudeMapButton = self.findChild(QRadioButton, 'activityAltitudeRadio')



        #Variables
        self.fields_lst = ['position_lat', 'position_long', 'timestamp','speed', 'heart_rate','altitude','cadence']
        self.summary_data_lst = ['total_elapsed_time','total_distance', 'avg_speed', 'max_speed', 'avg_heart_rate', 'max_heart_rate','total_ascent','total_descent','avg_cadence']
        self.mainDataDirectory = './garminFiles/'
        self.pickleStatsDirectory = self.mainDataDirectory + 'pickles/stats/'
        self.pickleDataDirectory = self.mainDataDirectory + 'pickles/data/'
        self.mapDirectory = self.mainDataDirectory + 'maps/'

        #Activity Button Functions
        self.activitySpeedPlotButton.stateChanged.connect(lambda: self.activityPlotButtons())
        self.activityCadencePlotButton.stateChanged.connect(lambda: self.activityPlotButtons())
        self.activityAltitudePlotButton.stateChanged.connect(lambda: self.activityPlotButtons())
        self.activityHeartRatePlotButton.stateChanged.connect(lambda: self.activityPlotButtons())

        self.activityNormalMapButton.toggled.connect(lambda: self.activityMapButtons(self.activityNormalMapButton, 'normal'))
        self.activitySpeedMapButton.toggled.connect(lambda: self.activityMapButtons(self.activitySpeedMapButton, 'speed'))
        self.activityHeartRateMapButton.toggled.connect(lambda: self.activityMapButtons(self.activityHeartRateMapButton, 'heart_rate'))
        self.activityAltitudeMapButton.toggled.connect(lambda: self.activityMapButtons(self.activityAltitudeMapButton, 'altitude'))
        self.activityCadenceMapButton.toggled.connect(lambda: self.activityMapButtons(self.activityCadenceMapButton, 'cadence'))
      
        self.activityDefaultRouteMap = folium.Map([-38, 145], zoom_start = 10)
        # save map data to data object
        url = self.mainDataDirectory + 'mainDefaultMap.html'
        self.activityDefaultRouteMap.save(url)
        webView = QWebEngineView()
        html_map = QtCore.QUrl.fromLocalFile(url)
        webView.load(html_map)
        self.activityMapFrame.addWidget(webView)



        #self.mainUpdateButton.clicked.connect(self.grabFile)
        self.mainShowActivityButton.clicked.connect(self.showActivityTab)
        self.mainRefreshButton.clicked.connect(self.showFiles)

        self.activitySpeedPlot = None
        self.activityHeartRatePlot = None
        self.activityAltitudePlot = None
        self.activityCadencePlot = None
       
   
        #self.profileGraphFrame.setBackground('w')

        
        #show app

        self.show()


        
    

    def getData(self, filename):

        data = fitdecode.FitReader(filename)
        allFrameData = []
        allSummaryData = []
        i = 0
        for frame in data:
            if isinstance(frame, fitdecode.records.FitDataMessage):
                #each frame is represented by FitHeader, FitDefinitionMessage, FitDataMessage (contains the data), FitCRC
                frameData = []
                summaryData = []
                if frame.name == 'record':
                    if frame.has_field('position_lat') and frame.has_field('position_long'):
                        frameData.append(frame.get_value('position_lat')/((2**32)/360))
                        frameData.append(frame.get_value('position_long')/((2**32)/360))
                    else:
                        continue
                    
                    for field in self.fields_lst[2:]:

                        if frame.has_field(field):
                            if field == 'timestamp':
                                if i == 0:
                                    initTime = timedelta(hours = frame.get_value(field).hour, minutes = frame.get_value(field).minute, seconds = frame.get_value(field).second)    
                                xTime = timedelta(hours = frame.get_value(field).hour, minutes = frame.get_value(field).minute, seconds = frame.get_value(field).second)
                                frameData.append(round(((xTime - initTime).total_seconds())/60,1))
                                i += 1
                            elif field == 'speed':
                                frameData.append(round(frame.get_value(field)*3.6,1))
                            elif field == 'altitude':
                                frameData.append(round(frame.get_value(field),1))
                            else:
                                frameData.append(frame.get_value(field))
                            
                        else:
                            frameData.append(np.nan)
                    allFrameData.append(frameData)
                elif frame.name == 'lap':
                    for stat in self.summary_data_lst:
                        if stat == 'total_elapsed_time':
                            summaryData.append(frame.get_value(stat)/60)
                        elif stat == 'total_distance':
                            summaryData.append(frame.get_value(stat)/1000)
                        elif stat == 'avg_speed' or stat == 'max_speed':
                            summaryData.append(round(frame.get_value(stat)*3.6,1))
                        else:
                            summaryData.append(frame.get_value(stat))
                    allSummaryData.append(summaryData)


        datadf = pd.DataFrame(allFrameData, columns = self.fields_lst)
        statsdf = pd.DataFrame(allSummaryData, columns = self.summary_data_lst)

        return statsdf, datadf

    def showActivityTab(self):
        self.activityGraphFrame.clear()
        #clearing map frame function
        for i in reversed(range(self.activityMapFrame.count())): 
            self.activityMapFrame.itemAt(i).widget().setParent(None)
        #e.g.folder/name.fit
        activityFileLoc = self.mainDataDirectory + str(self.allActivitiesList.currentItem().text())
        #e.g. name.fit
        activityFile = str(self.allActivitiesList.currentItem().text())
        #e.g. name
        self.activityName = activityFile[:-4]
        if os.path.exists(self.pickleStatsDirectory + self.activityName + '.pkl') == False:
            stats, df = self.getData(activityFileLoc)
            stats.to_pickle(self.pickleStatsDirectory + self.activityName + '.pkl')
            df.to_pickle(self.pickleDataDirectory + self.activityName + '.pkl')

        self.activityStats = pd.read_pickle(self.pickleStatsDirectory + self.activityName + '.pkl')
        self.activityDf = pd.read_pickle(self.pickleDataDirectory + self.activityName + '.pkl')

        if os.path.exists(self.mapDirectory + self.activityName + '_poly.html') == False:

            latitudes = list(self.activityDf.position_lat)
            longitudes = list(self.activityDf.position_long)
            timestamps = list(self.activityDf.timestamp)
            speeds = list(self.activityDf.speed)
            heart_rates = list(self.activityDf.heart_rate)
            cadences = list(self.activityDf.cadence)
            altitudes = list(self.activityDf.altitude)
            attribute_strings = ['Speed: ', 'Heart-rate: ', 'Altitude: ', 'Cadence: ']
            units = ['km/h', 'bpm', 'm', 'cpm']
            attributes = [speeds, heart_rates, altitudes, cadences]
            
            for i in range(len(attributes)):
                self.activityRouteMap = folium.Map([-38, 145], zoom_start = 10)
                if math.isnan(np.nanmin(attributes[i])) or math.isnan(np.nanmax(attributes[i])):
                    colourscale = branca.colormap.LinearColormap(['blue', 'cyan', 'green', 'orange','red'],vmin = 0,vmax = 0, caption = self.fields_lst[i+3])
                else:
                    colourscale = branca.colormap.LinearColormap(['blue', 'cyan', 'green', 'orange','red'],vmin = min(attributes[i]),vmax = max(attributes[i]), caption = self.fields_lst[i+3])

                for lat, lng, atr, time in zip(latitudes, longitudes, attributes[i], timestamps):
                    try:
                        html = f'''
                        <p style="color:blue">{attribute_strings[i]}{atr}<p/>
                        <p style="color:green">timestamp: {time}<p/>'''

                        iframe = folium.IFrame(html,
                                    width=200,
                                    height=200)

                        popup = folium.Popup(iframe,
                                            max_width=300)
                        
                        folium.CircleMarker([lat, lng],
                        popup = popup,
                        tooltip = f'<b>Data Summary</b><br><b>{attribute_strings[i]}</b>{atr} {units[i]}<br><b>Time</b>: {time} min',
                        radius = 3, fill=True,
                        color = 'b',
                        fill_color = colourscale(atr),
                        fill_opacity = 1.0
                        ).add_to(self.activityRouteMap)
                    except ValueError:
                        continue
            
                colourscale.add_to(self.activityRouteMap)
                url = self.mapDirectory + self.activityName + '_' + self.fields_lst[i+3] + '.html'
                self.activityRouteMap.save(url)
            self.activityRouteMap = folium.Map([-38, 145], zoom_start = 10)
            for lat, lng in zip(latitudes, longitudes):
                try:
                    folium.CircleMarker([lat, lng], 
                    radius = 3, fill=True,
                    color = 'r',
                    fill_opacity = 1.0
                    ).add_to(self.activityRouteMap)
                except ValueError:
                    continue
            url = self.mapDirectory + self.activityName + '_normal.html'
            self.activityRouteMap.save(url)

        url = self.mapDirectory + self.activityName + '_normal.html'
        webView = QWebEngineView()
        html_map = QtCore.QUrl.fromLocalFile(url)
        webView.load(html_map)
        self.activityMapFrame.addWidget(webView)

        return

    
    def activityMapButtons(self, btn, attribute):
        if btn.isChecked():
            for i in reversed(range(self.activityMapFrame.count())): 
                self.activityMapFrame.itemAt(i).widget().setParent(None)
            self.activityDefaultRouteMap = folium.Map([-38, 145], zoom_start = 10)
            # save map data to data object
            url = self.mapDirectory + self.activityName + '_' + attribute + '.html'
            webView = QWebEngineView()
            html_map = QtCore.QUrl.fromLocalFile(url)
            webView.load(html_map)
            self.activityMapFrame.addWidget(webView)

        return

    def showFiles(self):

        for filename in os.listdir(self.mainDataDirectory):
            if filename.endswith('.fit'):
                self.allActivitiesList.addItem(filename)
        return
    



    def activityPlotButtons(self):
        self.activityGraphFrame.addLegend(brush='k', offset = (-1,1))

        if self.activitySpeedPlotButton.isChecked():
            if self.activitySpeedPlot is None:
                self.activitySpeedPlot = self.activityGraphFrame.plot(self.activityDf.timestamp, self.activityDf.speed, pen = 'y', name = 'Speed')
            else:
                self.activityGraphFrame.addItem(self.activitySpeedPlot)
        else:
            self.activityGraphFrame.removeItem(self.activitySpeedPlot)
            
        if self.activityHeartRatePlotButton.isChecked():
            if self.activityHeartRatePlot is None:
                self.activityHeartRatePlot = self.activityGraphFrame.plot(self.activityDf.timestamp, self.activityDf.heart_rate, pen = 'r', name = 'Heart Rate')
            else:
                self.activityGraphFrame.addItem(self.activityHeartRatePlot)
        else:
            self.activityGraphFrame.removeItem(self.activityHeartRatePlot)

        if self.activityAltitudePlotButton.isChecked():
            if self.activityAltitudePlot is None:
                self.activityAltitudePlot = self.activityGraphFrame.plot(self.activityDf.timestamp, self.activityDf.altitude, pen = 'b', name = 'Altitude')
            else:
                self.activityGraphFrame.addItem(self.activityAltitudePlot)
        else:
            self.activityGraphFrame.removeItem(self.activityAltitudePlot)

        if self.activityCadencePlotButton.isChecked():
            if self.activityCadencePlot is None:
                self.activityCadencePlot = self.activityGraphFrame.plot(self.activityDf.timestamp, self.activityDf.cadence, pen = 'g', name = 'Cadence')
            else:
                self.activityGraphFrame.addItem(self.activityCadencePlot)
        else:
            self.activityGraphFrame.removeItem(self.activityCadencePlot)

        self.activityGraphFrame.setLabel("bottom", "Time (min)")
        
#initialize the app
        
app = QApplication(sys.argv)
UIWindow = UI()
app.exec_()
