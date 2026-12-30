from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from core.pixel_analyzer import pixel, plane
from PIL import Image


class ImageAnalysis:
    def build_inspect(self,inspect):
        row=self.row(inspect)
        self.channel=self.combo(row,[(v,v) for v in ["RGB","R","G","B","L"]])
        self.bit=self.combo(row,[("All bits","جميع البتات")]+[(f"Bit {i}",f"البت {i}") for i in range(8)])
        self.insview=self.preview(inspect)
        self.pixel_label=self.label(inspect,"Click a pixel","انقر على بكسل لفحصه")
        self.insview.picked.connect(self.inspect_pixel)
        self.channel.currentIndexChanged.connect(self.inspect_view)
        self.bit.currentIndexChanged.connect(self.inspect_view)
        self.figure=Figure(figsize=(5,1.6),tight_layout=True)
        self.chart=FigureCanvasQTAgg(self.figure)
        self.chart.setFixedHeight(155)
        inspect.addWidget(self.chart)

    def inspect_view(self):
        if self.image:
            key=self.channel.currentText()
            bit=self.bit.currentIndex()-1
            if key=="RGB":
                img=self.image if bit<0 else Image.merge("RGB",tuple(plane(self.image,ch,bit) for ch in "RGB"))
            else:
                img=plane(self.image,key,None if bit<0 else bit)
            self.insview.show_image(img)

    def inspect_pixel(self,x,y):
        if self.image:
            self.pixel_label.setText(pixel(self.image,x,y))

    def draw_hist(self,fig,canvas,hist,other=None):
        fig.clear()
        ax=fig.add_subplot()
        for key,color in zip("RGBL",("#df594e","#23a276","#397edf","#596373")):
            ax.plot(hist[key],color=color,lw=1,label=key)
            if other:
                ax.plot(other[key],color=color,lw=1,ls="--")
        ax.legend(loc="upper right",ncol=4,fontsize=7)
        ax.set_xlim(0,255)
        canvas.draw_idle()
