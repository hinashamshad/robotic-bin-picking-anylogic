#!/usr/bin/env python3
"""
Builds model/RoboticBinPicking.alp (AnyLogic 8.9.x native ALP format) and a stub-compilation
harness that type-checks every piece of Java code placed in the model.

Every XML element written here was copied from AnyLogic 8.9.x project files published by The
AnyLogic Company (github.com/the-anylogic-company/Alpyne, examples saved with AnyLogic 8.9.3,
8.9.4 and 8.9.7); only names, coordinates, colours and code were changed. The simulation logic
is not re-typed: the Java kernel model/java/BinPickingCore.java (between BEGIN-CORE and
END-CORE) is inserted verbatim into Main's "Additional class code".

Usage:  python tools/build_alp.py            (writes model/RoboticBinPicking.alp and build/stubcheck/)
"""
import os
import re
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = os.path.join(ROOT, "model", "java", "BinPickingCore.java")
OUT_ALP = os.path.join(ROOT, "model", "RoboticBinPicking.alp")
STUB_DIR = os.path.join(ROOT, "build", "stubcheck")

PKG = "roboticbinpicking"
MODEL_ID = 1765000000001
MAIN_ID = 1765000000002
_next = [1765000001000]


def nid():
    _next[0] += 1
    return _next[0]


def cdata(s):
    assert "]]>" not in s
    return "<![CDATA[" + s + "]]>"


def argb(r, g, b, a=255):
    v = (a << 24) | (r << 16) | (g << 8) | b
    return v - (1 << 32) if v >= (1 << 31) else v


# ---------------------------------------------------------------- colours
C = dict(white=argb(255, 255, 255), black=argb(0, 0, 0), floor=argb(236, 238, 241), conveyor=argb(120, 124, 130),
         order_conv=argb(150, 154, 160), asrs=argb(70, 90, 120), sku=argb(46, 204, 113), order=argb(0, 229, 238),
         robot=argb(52, 120, 200), robot_dark=argb(30, 70, 140), tes=argb(170, 170, 170), camera=argb(40, 40, 40),
         grip0=argb(214, 39, 40), grip1=argb(148, 103, 189), grip2=argb(255, 127, 14), text=argb(30, 30, 30),
         grey=argb(110, 110, 110), panel=argb(250, 250, 252), border=argb(200, 200, 205), yellow=argb(255, 230, 90),
         button=argb(225, 235, 248), cone=argb(255, 235, 120, 120), item=argb(255, 200, 0))

# ---------------------------------------------------------------- code fragments collected for the stub check
CODE = {"expr_obj": [], "expr_bool": [], "expr_color": [], "stmts": []}


# ---------------------------------------------------------------- XML element builders (templates from AnyLogic 8.9.x files)
def head(name, x, y, mode="SHAPE_DRAW_2D3D", public="true", label=(10, 10), extra_after_mode=""):
    return (f"<Id>{nid()}</Id>\n<Name>{cdata(name)}</Name>\n<X>{x}</X><Y>{y}</Y>\n"
            f"<Label><X>{label[0]}</X><Y>{label[1]}</Y></Label>\n<PublicFlag>{public}</PublicFlag>\n"
            f"<PresentationFlag>true</PresentationFlag>\n<ShowLabel>false</ShowLabel>\n<DrawMode>{mode}</DrawMode>\n"
            + extra_after_mode)


def after_mode(visible=None, onclick=None):
    s = ""
    if onclick:
        CODE["stmts"].append(onclick)
        s += f"<OnClickCode>{cdata(onclick)}</OnClickCode>\n"
    if visible:
        CODE["expr_bool"].append(visible)
        s += f"<VisibleCode>{cdata(visible)}</VisibleCode>\n"
    return s


def rect(name, x, y, w, h, fill, line=None, z=0, zh=0, mode="SHAPE_DRAW_2D3D", fill_code=None, visible=None, onclick=None, lw=1):
    s = "<Rectangle>\n" + head(name, x, y, mode, extra_after_mode=after_mode(visible, onclick))
    s += f"<EmbeddedIcon>false</EmbeddedIcon>\n<Z>{z}</Z>\n<ZHeight>{zh}</ZHeight>\n<LineWidth>{lw}</LineWidth>\n"
    s += (f"<LineColor>{line}</LineColor>\n" if line is not None else "<LineColor/>\n")
    s += "<LineMaterial>null</LineMaterial>\n<LineStyle>SOLID</LineStyle>\n"
    s += f"<Width>{w}</Width>\n<Height>{h}</Height>\n<Rotation>0.0</Rotation>\n"
    s += (f"<FillColor>{fill}</FillColor>\n" if fill is not None else "<FillColor/>\n")
    if fill_code:
        CODE["expr_color"].append(fill_code)
        s += f"<FillColorCode>{cdata(fill_code)}</FillColorCode>\n"
    s += "<FillMaterial>null</FillMaterial>\n</Rectangle>\n"
    return s


def oval(name, x, y, rx, ry, fill, z=0, zh=0, mode="SHAPE_DRAW_2D3D", fill_code=None, visible=None, line=None):
    s = "<Oval>\n" + head(name, x, y, mode, label=(0, 0), extra_after_mode=after_mode(visible))
    s += f"<EmbeddedIcon>false</EmbeddedIcon>\n<Z>{z}</Z>\n<ZHeight>{zh}</ZHeight>\n<LineWidth>1</LineWidth>\n"
    s += (f"<LineColor>{line}</LineColor>\n" if line is not None else "<LineColor/>\n")
    s += f"<LineMaterial>null</LineMaterial>\n<LineStyle>SOLID</LineStyle>\n<RadiusX>{rx}</RadiusX>\n<RadiusY>{ry}</RadiusY>\n<Rotation>0.0</Rotation>\n"
    s += f"<FillColor>{fill}</FillColor>\n"
    if fill_code:
        CODE["expr_color"].append(fill_code)
        s += f"<FillColorCode>{cdata(fill_code)}</FillColorCode>\n"
    s += "<FillMaterial>null</FillMaterial>\n</Oval>\n"
    return s


def text(name, x, y, txt, size=12, color=None, style=0, align="LEFT", code=None, visible=None, mode="SHAPE_DRAW_2D", onclick=None):
    color = C["text"] if color is None else color
    s = "<Text>\n" + head(name, x, y, mode, label=(0, -10), extra_after_mode=after_mode(visible, onclick))
    s += f"<EmbeddedIcon>false</EmbeddedIcon>\n<Z>0</Z>\n<Rotation>0.0</Rotation>\n<Color>{color}</Color>\n<Text>{cdata(txt)}</Text>\n"
    if code:
        CODE["expr_obj"].append(code)
        s += f"<TextCode>{cdata(code)}</TextCode>\n"
    s += f"<Font>\n<Name>SansSerif</Name>\n<Size>{size}</Size>\n<Style>{style}</Style>\n</Font>\n<Alignment>{align}</Alignment>\n</Text>\n"
    return s


def polyline(name, x, y, pts, color, lw=1, fill=None, closed=False, z=0, zh=0, visible=None, mode="SHAPE_DRAW_2D3D"):
    s = "<Polyline>\n" + head(name, x, y, mode, label=(10, 0), extra_after_mode=after_mode(visible))
    s += f"<EmbeddedIcon>false</EmbeddedIcon>\n<Z>{z}</Z>\n<ZHeight>{zh}</ZHeight>\n<LineWidth>{lw}</LineWidth>\n<LineColor>{color}</LineColor>\n"
    s += "<LineMaterial>null</LineMaterial>\n<LineStyle>SOLID</LineStyle>\n<BeginArrowSize>1</BeginArrowSize>\n<BeginArrowStyle>0</BeginArrowStyle>\n"
    s += "<EndArrowSize>1</EndArrowSize>\n<EndArrowStyle>0</EndArrowStyle>\n"
    s += (f"<FillColor>{fill}</FillColor>\n" if fill is not None else "<FillColor/>\n")
    s += "<FillMaterial>null</FillMaterial>\n<Points>\n"
    for px, py in pts:
        s += f"<Point><X>{px}</X><Y>{py}</Y><Z>0</Z></Point>\n"
    s += f"</Points>\n<Closed>{'true' if closed else 'false'}</Closed>\n</Polyline>\n"
    return s


def line(name, x, y, dx, dy, color, lw=1, z=0, zh=0, mode="SHAPE_DRAW_2D"):
    s = "<Line>\n" + head(name, x, y, mode, label=(10, 0))
    s += f"<EmbeddedIcon>false</EmbeddedIcon>\n<Z>{z}</Z>\n<ZHeight>{zh}</ZHeight>\n<LineWidth>{lw}</LineWidth>\n<LineColor>{color}</LineColor>\n"
    s += "<LineMaterial>null</LineMaterial>\n<LineStyle>SOLID</LineStyle>\n<BeginArrowSize>1</BeginArrowSize>\n<BeginArrowStyle>0</BeginArrowStyle>\n"
    s += f"<EndArrowSize>1</EndArrowSize>\n<EndArrowStyle>0</EndArrowStyle>\n<Dx>{dx}</Dx>\n<Dy>{dy}</Dy>\n<Dz>0</Dz>\n</Line>\n"
    return s


def group(name, x, y, children, visible=None, mode="SHAPE_DRAW_2D3D"):
    s = "<Group>\n" + head(name, x, y, mode, label=(10, 0), extra_after_mode=after_mode(visible))
    s += "<EmbeddedIcon>false</EmbeddedIcon>\n<Z>0</Z>\n<Rotation>0.0</Rotation>\n\n<Presentation>\n" + "".join(children) + "</Presentation>\n\n</Group>\n"
    return s


def button(name, x, y, w, h, label, onclick, fill=None):
    """Clickable rounded control: a rectangle with OnClickCode plus a caption (AnyLogic 'clickable shape' pattern)."""
    return (rect(name + "Btn", x, y, w, h, C["button"] if fill is None else fill, line=C["border"], mode="SHAPE_DRAW_2D", onclick=onclick)
            + text(name + "Cap", x + w / 2, y + h / 2 - 7, label, size=11, align="CENTER"))


def editbox(name, x, y, w, link, minv=None, maxv=None):
    ext = '<Font Name="Dialog" Size="11" Style="0"/>\n'
    if minv is not None:
        ext += f"<MinValue>{cdata(str(minv))}</MinValue>\n"
    if maxv is not None:
        ext += f"<MaxValue>{cdata(str(maxv))}</MaxValue>\n"
    ext += f"<LinkTo>true</LinkTo>\n<Link>{link}</Link>\n"
    return (f'<Control Type="EditBox">\n<EmbeddedIcon>false</EmbeddedIcon>\n' + head(name, x, y, label=(0, -10)) +
            f'<BasicProperties Width="{w}" Height="22">\n<EmbeddedIcon>false</EmbeddedIcon>\n<FillColor/>\n<TextColor/>\n<Enabled>true</Enabled>\n</BasicProperties>\n'
            f"<ExtendedProperties>\n{ext}</ExtendedProperties>\n</Control>\n")


def checkbox(name, x, y, w, label, link):
    return (f'<Control Type="CheckBox">\n<EmbeddedIcon>false</EmbeddedIcon>\n' + head(name, x, y, label=(0, -10)) +
            f'<BasicProperties Width="{w}" Height="24">\n<EmbeddedIcon>false</EmbeddedIcon>\n<TextColor/>\n<Enabled>true</Enabled>\n</BasicProperties>\n'
            f'<ExtendedProperties>\n<Font Name="Dialog" Size="11" Style="0"/>\n<LabelText>{cdata(label)}</LabelText>\n'
            f"<LinkTo>true</LinkTo>\n<Link>{link}</Link>\n</ExtendedProperties>\n</Control>\n")


def radio(name, x, y, w, h, labels, link):
    btns = "".join(f"<Button>{cdata(l)}</Button>\n" for l in labels)
    return (f'<Control Type="RadioButtons">\n<EmbeddedIcon>false</EmbeddedIcon>\n' + head(name, x, y, label=(0, -10)) +
            f'<BasicProperties Width="{w}" Height="{h}">\n<EmbeddedIcon>false</EmbeddedIcon>\n<TextColor/>\n<Enabled>true</Enabled>\n</BasicProperties>\n'
            f'<ExtendedProperties>\n<Font Name="Dialog" Size="11" Style="0"/>\n<Orientation>VERTICAL</Orientation>\n{btns}'
            f"<LinkTo>true</LinkTo>\n<Link>{link}</Link>\n</ExtendedProperties>\n</Control>\n")


def recurrence(period):
    return (f"<RecurrenceProperties>\n<Id>{nid()}</Id>\n<OccurrenceAtTime>true</OccurrenceAtTime>\n<OccurrenceDate>1765000000000</OccurrenceDate>\n"
            f'<OccurrenceTime Class="CodeUnitValue">\n<Code>{cdata("0")}</Code>\n<Unit Class="TimeUnits">{cdata("SECOND")}</Unit>\n</OccurrenceTime>\n'
            f'<RecurrenceCode Class="CodeUnitValue">\n<Code>{cdata(str(period))}</Code>\n<Unit Class="TimeUnits">{cdata("SECOND")}</Unit>\n</RecurrenceCode>\n'
            "</RecurrenceProperties>\n")


def chart_frame(w, h):
    return (f"<EmbeddedIcon>false</EmbeddedIcon>\n<Width>{w}</Width>\n<Height>{h}</Height>\n<BackgroundColor/>\n<BorderColor/>\n"
            f"<ChartArea>\n<XOffset>50</XOffset>\n<YOffset>25</YOffset>\n<Width>{w - 70}</Width>\n<Height>{h - 75}</Height>\n"
            f"<BackgroundColor>-1</BackgroundColor>\n<BorderColor>-16777216</BorderColor>\n<GridColor>-12566464</GridColor>\n</ChartArea>\n"
            "<Legend>\n<Place>SOUTH</Place>\n<TextColor>-16777216</TextColor>\n<Size>30</Size>\n</Legend>\n"
            "<Labels>\n<HorLabelsPosition>DEFAULT</HorLabelsPosition>\n<VerLabelsPosition>DEFAULT</VerLabelsPosition>\n<TextColor>-12566464</TextColor>\n</Labels>\n"
            "<ShowLegend>true</ShowLegend>\n")


def timeplot(name, x, y, w, h, series, period=60.0, window=36000):
    s = "<TimePlot>\n" + head(name, x, y, "SHAPE_DRAW_2D", label=(0, -10)) + "<AutoUpdate>true</AutoUpdate>\n" + recurrence(period)
    s += chart_frame(w, h)
    s += ("<TimeWindowsMovementType>MOVEMENT_WITH_DATA</TimeWindowsMovementType>\n<TimeWindowUnits>MODEL_TIME_UNIT</TimeWindowUnits>\n"
          f"<VerScaleFromExpression>{cdata('0')}</VerScaleFromExpression>\n<VerScaleToExpression>{cdata('1')}</VerScaleToExpression>\n"
          "<VerScaleType>AUTO</VerScaleType>\n<DrawLine>true</DrawLine>\n<Interpolation>LINEAR</Interpolation>\n")
    for title, expr, col in series:
        CODE["expr_obj"].append(expr)
        s += (f"<DatasetExpression>\n<Title>{cdata(title)}</Title>\n<Id>{nid()}</Id>\n<Expression>{cdata('myDataSet')}</Expression>\n"
              f"<Color>{col}</Color>\n<Expression2>{cdata(expr)}</Expression2>\n<Expression2Flag>true</Expression2Flag>\n"
              "<PointStyle>NONE</PointStyle>\n<LineWidth>2.0</LineWidth>\n</DatasetExpression>\n")
    s += (f"<SamplesToKeep>10000</SamplesToKeep>\n<TimeWindowExpression>{cdata(str(window))}</TimeWindowExpression>\n"
          "<FillAreaUnderLine>false</FillAreaUnderLine>\n<LabelFormat>MODEL_TIME_UNITS</LabelFormat>\n</TimePlot>\n")
    return s


def barchart(name, x, y, w, h, items, period=5.0):
    s = "<BarChart>\n" + head(name, x, y, "SHAPE_DRAW_2D", label=(0, -10)) + "<AutoUpdate>true</AutoUpdate>\n" + recurrence(period)
    s += chart_frame(w, h)
    for title, expr, col in items:
        CODE["expr_obj"].append(expr)
        s += f"<DataItem>\n<Id>{nid()}</Id>\n<Expression>{cdata(expr)}</Expression>\n<Color>{col}</Color>\n<Title>{cdata(title)}</Title>\n</DataItem>\n"
    s += (f"<ScaleFromExpression>{cdata('0')}</ScaleFromExpression>\n<ScaleToExpression>{cdata('1')}</ScaleToExpression>\n<ScaleType>AUTO</ScaleType>\n"
          "<Bars>\n<Direction>UP</Direction>\n<RelativeWidth>0.8</RelativeWidth>\n</Bars>\n</BarChart>\n")
    return s


def window3d(name, x, y, w, h, camera):
    return (f'<Control Type="Window3D">\n<Id>{nid()}</Id>\n<Name>{cdata(name)}</Name>\n<X>{x}</X><Y>{y}</Y>\n<Width>{w}</Width>\n<Height>{h}</Height>\n'
            "<MakeDefaultViewArea>false</MakeDefaultViewArea>\n<Label><X>0</X><Y>-10</Y></Label>\n<ShowLabel>false</ShowLabel>\n"
            f"<FollowCamera>false</FollowCamera>\n<NavigationType>full</NavigationType>\n<FarClippingDistance>5000</FarClippingDistance>\n<Camera>{camera}</Camera>\n</Control>\n")


def camera3d(name, x, y, z, rx, rz):
    return (f"<Camera3D>\n<Id>{nid()}</Id>\n<Name>{cdata(name)}</Name>\n<X>{x}</X><Y>{y}</Y><Z>{z}</Z>\n<Label><X>0</X><Y>-10</Y></Label>\n"
            f"<ShowLabel>false</ShowLabel>\n<RotationX>{rx}</RotationX>\n<RotationZ>{rz}</RotationZ>\n</Camera3D>\n")


def area(name, x, y, w, h, title):
    return (f"<Area>\n<Id>{nid()}</Id>\n<Name>{cdata(name)}</Name>\n<X>{x}</X><Y>{y}</Y>\n<Label><X>0</X><Y>-10</Y></Label>\n"
            f"<PublicFlag>false</PublicFlag>\n<PresentationFlag>true</PresentationFlag>\n<ShowLabel>false</ShowLabel>\n"
            f"<Title>{cdata(title)}</Title>\n<Width>{w}</Width>\n<Height>{h}</Height>\n</Area>\n")


# ---------------------------------------------------------------- model-level elements
PARAMS = []   # (name, type, default, editor, description)
VARS = []     # (name, type, init)
FUNCS = []    # (name, returnType or None, [(pname, ptype)], body)


def param(name, typ, default, editor="TEXT_BOX", desc=""):
    PARAMS.append((name, typ, default, editor, desc))


def var(name, typ, init):
    VARS.append((name, typ, init))


def func(name, ret, params, body):
    FUNCS.append((name, ret, params, body))


def param_xml(name, typ, default, editor, y):
    return (f'<Variable Class="Parameter">\n<Id>{nid()}</Id>\n<Name>{cdata(name)}</Name>\n<X>-560</X><Y>{y}</Y>\n<Label><X>10</X><Y>0</Y></Label>\n'
            "<PublicFlag>false</PublicFlag>\n<PresentationFlag>true</PresentationFlag>\n<ShowLabel>true</ShowLabel>\n"
            f'<Properties SaveInSnapshot="true" ModificatorType="STATIC">\n<Type>{cdata(typ)}</Type>\n<UnitType>{cdata("NONE")}</UnitType>\n'
            f'<SdArray>false</SdArray>\n<DefaultValue Class="CodeValue">\n<Code>{cdata(default)}</Code>\n</DefaultValue>\n'
            f"<ParameterEditor>\n<Id>{nid()}</Id>\n<EditorContolType>{editor}</EditorContolType>\n<MinSliderValue>{cdata('0')}</MinSliderValue>\n"
            f"<MaxSliderValue>{cdata('100')}</MaxSliderValue>\n<DelimeterType>NO_DELIMETER</DelimeterType>\n</ParameterEditor>\n</Properties>\n</Variable>\n")


def var_xml(name, typ, init, y):
    return (f'<Variable Class="PlainVariable">\n<Id>{nid()}</Id>\n<Name>{cdata(name)}</Name>\n<X>-360</X><Y>{y}</Y>\n<Label><X>10</X><Y>0</Y></Label>\n'
            "<PublicFlag>false</PublicFlag>\n<PresentationFlag>true</PresentationFlag>\n<ShowLabel>true</ShowLabel>\n"
            f'<Properties SaveInSnapshot="true" Constant="false" AccessType="public" StaticVariable="false">\n<Type>{cdata(typ)}</Type>\n'
            f'<InitialValue Class="CodeValue">\n<Code>{cdata(init)}</Code>\n</InitialValue>\n</Properties>\n</Variable>\n')


def func_xml(name, ret, params, body, y):
    s = (f'<Function AccessType="default" StaticFunction="false">\n<ReturnModificator>{"RETURNS_VALUE" if ret else "VOID"}</ReturnModificator>\n'
         f"<ReturnType>{cdata(ret or 'double')}</ReturnType>\n<Id>{nid()}</Id>\n<Name>{cdata(name)}</Name>\n<X>-160</X><Y>{y}</Y>\n"
         "<Label><X>10</X><Y>0</Y></Label>\n<PublicFlag>false</PublicFlag>\n<PresentationFlag>true</PresentationFlag>\n<ShowLabel>true</ShowLabel>\n")
    for pn, pt in params:
        s += f"<Parameter>\n<Name>{cdata(pn)}</Name>\n<Type>{cdata(pt)}</Type>\n</Parameter>\n"
    s += f"<Body>{cdata(body)}</Body>\n</Function>\n"
    return s


def cyclic_event_xml(name, period, action, y):
    CODE["stmts"].append(action)
    return (f"<Event>\n<Id>{nid()}</Id>\n<Name>{cdata(name)}</Name>\n<X>-160</X><Y>{y}</Y>\n<Label><X>10</X><Y>0</Y></Label>\n"
            "<PublicFlag>false</PublicFlag>\n<PresentationFlag>true</PresentationFlag>\n<ShowLabel>true</ShowLabel>\n"
            '<Properties TriggerType="timeout" Mode="cyclic">\n'
            f'<Timeout Class="CodeUnitValue">\n<Code>{cdata(str(period))}</Code>\n<Unit Class="TimeUnits">{cdata("SECOND")}</Unit>\n</Timeout>\n'
            f'<Rate Class="CodeUnitValue">\n<Code>{cdata("1")}</Code>\n<Unit Class="RateUnits">{cdata("PER_SECOND")}</Unit>\n</Rate>\n'
            f"<Id>{nid()}</Id>\n<OccurrenceAtTime>true</OccurrenceAtTime>\n<OccurrenceDate>1765000000000</OccurrenceDate>\n"
            f'<OccurrenceTime Class="CodeUnitValue">\n<Code>{cdata("0")}</Code>\n<Unit Class="TimeUnits">{cdata("SECOND")}</Unit>\n</OccurrenceTime>\n'
            f'<RecurrenceCode Class="CodeUnitValue">\n<Code>{cdata(str(period))}</Code>\n<Unit Class="TimeUnits">{cdata("SECOND")}</Unit>\n</RecurrenceCode>\n'
            f"<Condition>{cdata('false')}</Condition>\n</Properties>\n<Action>{cdata(action)}</Action>\n</Event>\n")


def dynamic_event_xml(name, params, action, y):
    s = (f"<DynamicEventClass>\n<Id>{nid()}</Id>\n<Name>{cdata(name)}</Name>\n<X>-160</X><Y>{y}</Y>\n<Label><X>10</X><Y>0</Y></Label>\n"
         "<PublicFlag>false</PublicFlag>\n<PresentationFlag>true</PresentationFlag>\n<ShowLabel>true</ShowLabel>\n")
    for pn, pt in params:
        s += f"<Parameter>\n<Name>{cdata(pn)}</Name>\n<Type>{cdata(pt)}</Type>\n</Parameter>\n"
    s += f"<Action>{cdata(action)}</Action>\n</DynamicEventClass>\n"
    return s


# ======================================================================================
# MODEL CONTENT
# ======================================================================================
# ---- parameters (Experiment inputs) ----
param("strategyNumber", "int", "1", desc="1 = minimal detection time, 2 = minimal gripper exchanges (Section 3.4)")
param("randomSeed", "int", "2026", desc="seed of the synthetic dataset and the order stream")
param("experimentMode", "int", "0", desc="0 = animated single run, 1 = comparative paired replications, 2 = sensitivity sweep")
param("numReplications", "int", "30")
param("numOrders", "int", "1000")
param("orderSizeMin", "int", "1")
param("orderSizeMax", "int", "5")
param("gripperExchangeTime", "double", "10.0", desc="s, Section 4.2")
param("pickTransferTime", "double", "8.0", desc="s, Section 4.2")
param("returnToIdleTime", "double", "2.5", desc="s, Section 4.2")
param("skuConveyorSpeed", "double", "0.5")
param("inboundLength", "double", "6.0")
param("returnLength", "double", "6.0")
param("totePitch", "double", "0.8")
param("maxTotesInbound", "int", "3")
param("initialGripper", "int", "-1", desc="-1 AUTO, 0 = 2F, 1 = SG, 2 = VAC")
param("exchangeVariant", "int", "0", desc="0 = retain current (baseline), 1 = retain current + look-ahead (extension)")
param("lookaheadHorizon", "int", "5")
param("successDenominator", "double", "20.0", desc="ASSUMPTION: items per tote for count->probability")
param("successModelPoisson", "boolean", "false", "CHECK_BOX")
param("detectionTimeScale", "double", "1.0")
param("detectionRetryEnabled", "boolean", "false", "CHECK_BOX", desc="EXTENSION, off in the baseline")
param("maxDetectionRetries", "int", "2")
param("poissonOrderArrivals", "boolean", "false", "CHECK_BOX")
param("orderArrivalRatePerHour", "double", "120.0")
param("datasetFromFile", "boolean", "false", "CHECK_BOX", desc="load ../data/synthetic_items_500.csv instead of generating")
param("datasetFile", "String", '"../data/synthetic_items_500.csv"')
param("resultsFolder", "String", '"../results"')
param("animationStep", "double", "0.2", desc="s of model time between animation updates")
param("maxSimTime", "double", "1.0e7")
param("pauseWhenFinished", "boolean", "true", "CHECK_BOX")
param("exportOnFinish", "boolean", "false", "CHECK_BOX")

# ---- variables ----
var("station", "PickingEngine", "null")  # the running picking-station kernel
var("engineT0", "double", "0")
var("engineGeneration", "int", "0")
var("engineFinishedReported", "boolean", "false")
var("lastResult", "RunResult", "null")
var("statusText", "String", '"Initialising"')
var("batchText", "String", '"No batch experiment run yet (use the Results view)."')
var("visibleTotes", "java.util.ArrayList<SKUTote>", "new java.util.ArrayList<SKUTote>()")
var("cmpMean", "double[][]", "new double[6][2]")
var("cmpHalf", "double[][]", "new double[6][2]")
var("uiStrategy", "int", "0")
var("uiSeed", "int", "2026")
var("uiNumOrders", "int", "1000")
var("uiExchangeTime", "double", "10.0")
var("uiPickTime", "double", "8.0")
var("uiConveyorSpeed", "double", "0.5")
var("uiMaxTotes", "int", "3")
var("uiDetScale", "double", "1.0")
var("uiRetry", "boolean", "false")

# ---- functions ----
func("buildConfig", "SimConfig", [], r"""// Collects all inputs into one SimConfig (centralised parameter database of the kernel).
SimConfig c = new SimConfig();
c.strategy = SelectionStrategy.fromPaperNumber(uiStrategy + 1);
c.exchangeVariant = exchangeVariant == 1 ? ExchangeVariant.RETAIN_CURRENT_LOOKAHEAD : ExchangeVariant.RETAIN_CURRENT;
c.lookaheadHorizon = lookaheadHorizon;
c.seed = uiSeed;
c.numOrders = uiNumOrders;
c.orderSizeMin = orderSizeMin;
c.orderSizeMax = orderSizeMax;
c.gripperExchangeTime = uiExchangeTime;
c.pickTransferTime = uiPickTime;
c.returnToIdleTime = returnToIdleTime;
c.skuConveyorSpeed = uiConveyorSpeed;
c.orderConveyorSpeed = uiConveyorSpeed;
c.inboundLength = inboundLength;
c.returnLength = returnLength;
c.totePitch = totePitch;
c.maxTotesInbound = uiMaxTotes;
c.initialGripper = initialGripper;
c.detection.successDenominator = successDenominator;
c.detection.successModel = successModelPoisson ? SuccessModel.POISSON_AT_LEAST_ONE : SuccessModel.FRACTION_OF_DENOMINATOR;
for (int g = 0; g < 3; g++)
	for (int m = 0; m < 3; m++) {
		c.detection.timeMean[g][m] *= uiDetScale;
		c.detection.timeSd[g][m] *= uiDetScale;
	}
c.detectionRetryEnabled = uiRetry;
c.maxDetectionRetries = maxDetectionRetries;
c.orderArrivalMode = poissonOrderArrivals ? OrderArrivalMode.POISSON : OrderArrivalMode.BACKLOG;
c.orderArrivalRatePerHour = orderArrivalRatePerHour;
c.maxSimTime = maxSimTime;
c.validate();
return c;""")

func("generateSyntheticDataset", "SKUItem[]", [("c", "SimConfig")], r"""// Section 3.2: 500 virtual items. Either generated in-model (seeded) or loaded from the CSV
// written by scripts/generate_dataset.py / RunExperiments (identical for the same seed).
if (datasetFromFile) {
	try {
		java.util.List<String> lines = java.nio.file.Files.readAllLines(java.nio.file.Paths.get(datasetFile), java.nio.charset.StandardCharsets.UTF_8);
		SKUItem[] items = DatasetGenerator.parseCsv(lines);
		traceln("Loaded " + items.length + " virtual items from " + datasetFile);
		return items;
	} catch (Exception ex) {
		traceln("Could not read " + datasetFile + " (" + ex.getMessage() + "); generating the dataset in-model instead.");
	}
}
return DatasetGenerator.generate(c.numVirtualItems, c.seed, c.compatibilityShare, c.detection);""")

func("resetSimulation", None, [], r"""// (Re)starts the picking station with the current settings. Pending station ticks of the
// previous run are invalidated through engineGeneration.
SimConfig c = buildConfig();
SKUItem[] items = generateSyntheticDataset(c);
station = new PickingEngine(c, items);
engineT0 = time();
engineGeneration++;
engineFinishedReported = false;
lastResult = null;
statusText = "Running: " + c.strategy.label + " | seed " + c.seed + " | " + c.numOrders + " orders";
scheduleNextEngineEvent();
updateAnimation();""")

func("scheduleNextEngineEvent", None, [], r"""// Synchronises the kernel's future-event list with AnyLogic's clock: exactly one EngineTick
// dynamic event is pending at any time, at the kernel's next event time.
if (station == null) return;
double t = station.nextEventTime();
if (Double.isInfinite(t)) { onEngineFinished(); return; }
create_EngineTick(Math.max(0, engineT0 + t - time()), engineGeneration);""")

func("onEngineTick", None, [("gen", "int")], r"""if (gen != engineGeneration || station == null) return;
station.processEventsUntil(time() - engineT0);
if (station.finished) onEngineFinished();
else scheduleNextEngineEvent();""")

func("onEngineFinished", None, [], r"""if (engineFinishedReported || station == null) return;
engineFinishedReported = true;
lastResult = station.results();
statusText = "Finished: " + station.cfg.strategy.label + " | " + lastResult.ordersCompleted + " orders, "
	+ lastResult.itemsPicked + " items | conservation " + station.verifyConservation();
traceln(RunResult.csvHeader());
traceln(lastResult.csvRow());
updateAnimation();
if (exportOnFinish) exportSimulationResults();
if (pauseWhenFinished) pauseSimulation();""")

func("checkGripperCompatibility", "boolean", [("item", "SKUItem"), ("gripper", "int")], "return item != null && gripper >= 0 && gripper < 3 && item.compatible[gripper];")
func("calculateCycleTime", "double", [], r"""// Average item cycle time = elapsed station time / items picked (Validation_Report, definition D1).
if (station == null || station.stats.itemsPicked == 0) return 0;
double T = station.finished ? station.results().makespan : time() - engineT0;
return T / station.stats.itemsPicked;""")
func("calculateThroughput", "double", [("perOrders", "boolean")], r"""// Items (or completed orders) per hour of elapsed station time.
if (station == null) return 0;
double T = station.finished ? station.results().makespan : time() - engineT0;
if (T <= 0) return 0;
return (perOrders ? station.stats.ordersCompleted : station.stats.itemsPicked) * 3600.0 / T;""")
func("kpi", "double", [("k", "int")], r"""// Live indicators used by the dashboard and charts.
if (station == null) return 0;
double T = Math.max(1e-9, time() - engineT0);
switch (k) {
	case 0: return station.stats.itemsPicked;
	case 1: return station.stats.ordersCompleted;
	case 2: return calculateCycleTime();
	case 3: return calculateThroughput(true);
	case 4: return calculateThroughput(false);
	case 5: return station.tes.exchanges;
	case 6: return station.vision.detections == 0 ? 0 : station.vision.detectionTimeTotal / station.vision.detections;
	case 7: return station.tes.exchangeTimeTotal;
	case 8: return Math.min(1, station.robotBusyTime() / Math.max(1e-9, station.now));
	case 9: return station.stats.toteWaitTime + (station.robot.state == RobotState.WAITING_FOR_SKU_TOTE ? T - station.robot.stateStart : 0);
	case 10: return station.vision.failures;
	case 11: return station.vision.retries;
	case 12: return station.workInProgressOrders();
	case 13: return station.totesInSystem();
	case 14: return station.pendingRequests();
	default: return 0;
}""")
func("kpiText", "String", [("k", "int")], r"""double v = kpi(k);
switch (k) {
	case 2: case 6: return String.format(java.util.Locale.ROOT, "%.2f s", v);
	case 3: case 4: return String.format(java.util.Locale.ROOT, "%.1f /h", v);
	case 7: case 9: return String.format(java.util.Locale.ROOT, "%.0f s", v);
	case 8: return String.format(java.util.Locale.ROOT, "%.1f %%", 100 * v);
	default: return String.format(java.util.Locale.ROOT, "%.0f", v);
}""")
func("robotActivity", "double", [("k", "int")], r"""// Share of elapsed time per activity group (robot activity distribution chart).
if (station == null || station.now <= 0) return 0;
RobotState[][] groups = {
	{RobotState.DETECTING, RobotState.SELECTING_PICK_POINT},
	{RobotState.PICKING, RobotState.TRANSFERRING, RobotState.PLACING},
	{RobotState.MOVING_TO_TES, RobotState.EXCHANGING_GRIPPER, RobotState.RETURNING_FROM_TES},
	{RobotState.RETURNING_TO_IDLE},
	{RobotState.WAITING_FOR_SKU_TOTE},
	{RobotState.IDLE, RobotState.CHECKING_COMPATIBILITY, RobotState.SELECTING_GRIPPER, RobotState.FINISHED}};
double s = 0;
for (RobotState st : groups[k]) s += station.stateTimeIncludingCurrent(st);
return s / station.now;""")
func("mountedGripperName", "String", [], r"""if (station == null || station.tes.mounted < 0) return "none";
GripperType g = GripperType.of(station.tes.mounted);
return g.code + " - " + g.device;""")
func("detectionModeName", "String", [], r"""if (station == null || station.vision.lastMode < 0) return "-";
return DetectionMode.of(station.vision.lastMode).name() + (station.robot.state == RobotState.DETECTING ? " (detecting)" : "");""")
func("gripperColor", "java.awt.Color", [("g", "int")], r"""if (g == 0) return new java.awt.Color(214, 39, 40);
if (g == 1) return new java.awt.Color(148, 103, 189);
if (g == 2) return new java.awt.Color(255, 127, 14);
return new java.awt.Color(160, 160, 160);""")
func("stateColor", "java.awt.Color", [("k", "int")], r"""if (station != null && station.robot.state.ordinal() == k) return new java.awt.Color(255, 170, 40);
return new java.awt.Color(232, 236, 242);""")
func("toteShape", "ShapeGroup", [("i", "int")], "\n".join(
    [f"if (i == {i}) return skuTote{i};" for i in range(8)] + ["return null;"]))
func("toteLabel", "String", [("i", "int")], r"""if (station == null || i >= visibleTotes.size()) return "";
SKUTote t = visibleTotes.get(i);
return station.items[t.itemIndex].skuId + (t.linesTotal > 1 ? " x" + t.linesTotal : "");""")
func("toteColor", "java.awt.Color", [("i", "int")], r"""if (station == null || i >= visibleTotes.size()) return new java.awt.Color(46, 204, 113);
SKUTote t = visibleTotes.get(i);
if (t.state == ToteState.AT_PICK_POSITION) return new java.awt.Color(255, 230, 90);
if (t.state == ToteState.RETURNING_TO_ASRS || t.state == ToteState.CLEARING) return new java.awt.Color(140, 200, 160);
return new java.awt.Color(46, 204, 113);""")
func("orderShape", "ShapeGroup", [("s", "int")], "if (s == 0) return orderTote0;\nif (s == 1) return orderTote1;\nreturn orderTote2;")
func("orderLabel", "String", [("s", "int")], r"""if (station == null || s >= station.slots.length) return "";
OrderTote o = station.slots[s];
if (o.order == null) return o.state == SlotState.EMPTY_TOTE_ARRIVING ? "empty tote" : "-";
return "Order #" + o.order.orderId + "  " + o.order.picked + "/" + o.order.itemIndex.length;""")
func("updateAnimation", None, [], r"""// Copies the kernel's state at the current model time into the 2D/3D shapes, so the
// animation always shows simulated events (no decorative motion).
if (station == null) return;
double t = time() - engineT0;
visibleTotes.clear();
visibleTotes.addAll(station.inbound);
visibleTotes.addAll(station.returning);
for (int i = 0; i < 8; i++) {
	ShapeGroup g = toteShape(i);
	if (i < visibleTotes.size()) {
		double[] p = StationLayout.totePosition(station, visibleTotes.get(i), t);
		g.setX(p[0]);
		g.setY(p[1]);
		g.setVisible(true);
	} else g.setVisible(false);
}
for (int s = 0; s < 3; s++) {
	ShapeGroup g = orderShape(s);
	if (s < station.slots.length && station.slots[s].state != SlotState.CLOSED) {
		double[] p = StationLayout.orderTotePosition(station, station.slots[s], t);
		g.setX(p[0]);
		g.setY(p[1]);
		g.setVisible(true);
	} else g.setVisible(false);
}
double[] tool = StationLayout.robotTool(station, t);
double bx = StationLayout.ROBOT_BASE_X, by = StationLayout.ROBOT_BASE_Y;
double[] el = StationLayout.elbow(bx, by, tool[0], tool[1], 100, 100);
robotLink1.setRotation(Math.atan2(el[1] - by, el[0] - bx));
robotLink2.setX(el[0]);
robotLink2.setY(el[1]);
robotLink2.setRotation(Math.atan2(tool[1] - el[1], tool[0] - el[0]));
robotTool.setX(tool[0]);
robotTool.setY(tool[1]);
RobotState rs = station.robot.state;
carriedItem.setVisible(rs == RobotState.TRANSFERRING || rs == RobotState.PLACING);
carriedItem.setX(tool[0]);
carriedItem.setY(tool[1]);""")
func("exportSimulationResults", None, [], r"""// Writes the result row, the pick log and order completions of the current run to resultsFolder.
if (station == null) return;
try {
	java.nio.file.Path dir = java.nio.file.Paths.get(resultsFolder);
	java.nio.file.Files.createDirectories(dir);
	RunResult r = station.results();
	String tag = "anylogic_" + station.cfg.strategy.name().toLowerCase() + "_seed" + station.cfg.seed;
	java.util.List<String> a = new java.util.ArrayList<String>();
	a.add(RunResult.csvHeader());
	a.add(r.csvRow());
	java.nio.file.Files.write(dir.resolve(tag + "_summary.csv"), a, java.nio.charset.StandardCharsets.UTF_8);
	java.util.List<String> p = new java.util.ArrayList<String>();
	p.add("seq,order_id,item_id,slot,gripper,mode,exchanged,cycle_start_s,wait_tote_s,detection_time_s,pick_done_s,cycle_end_s,attempts");
	for (PickRecord x : station.stats.picks)
		p.add(x.seq + "," + x.orderId + "," + x.itemId + "," + (x.slot + 1) + "," + GripperType.of(x.gripper).code + ","
			+ DetectionMode.of(x.mode).name() + "," + x.exchanged + "," + f4(x.cycleStart) + "," + f4(x.waitTote) + ","
			+ f4(x.detectionTime) + "," + f4(x.pickDone) + "," + f4(x.cycleEnd) + "," + x.attempts);
	java.nio.file.Files.write(dir.resolve(tag + "_picklog.csv"), p, java.nio.charset.StandardCharsets.UTF_8);
	statusText = "Exported to " + dir.toAbsolutePath();
	traceln(statusText);
} catch (Exception ex) {
	traceln("Export failed: " + ex);
}""")
func("runComparativeExperiment", None, [], r"""// Experiment 3: paired replications of both strategies with identical datasets, order
// streams and settings (seeds uiSeed .. uiSeed+n-1). Runs the kernel without animation.
SimConfig base = buildConfig();
int n = Math.max(2, numReplications);
RunResult[][] r = runPairedReplications(base, n, uiSeed);
for (int s = 0; s < 2; s++) {
	double[][] m = new double[6][n];
	for (int i = 0; i < n; i++) {
		m[0][i] = r[s][i].avgItemCycleTime; m[1][i] = r[s][i].itemsPerHour; m[2][i] = r[s][i].ordersPerHour;
		m[3][i] = r[s][i].exchangesPerPick; m[4][i] = r[s][i].avgDetectionTime; m[5][i] = r[s][i].gripperExchanges;
	}
	for (int k = 0; k < 6; k++) {
		double[] q = meanSdCi(m[k]);
		cmpMean[k][s] = q[0];
		cmpHalf[k][s] = q[2];
	}
}
batchText = String.format(java.util.Locale.ROOT,
	"Paired replications: %d per strategy (seeds %d..%d)%n"
	+ "                          Min. detection      Min. exchanges     Paper (Table 1)%n"
	+ "Avg item cycle time (s)   %7.2f +/- %.2f    %7.2f +/- %.2f    39.31 / 38.17%n"
	+ "Items per hour            %7.1f +/- %.1f    %7.1f +/- %.1f    (94.3 / 91.6 'orders')%n"
	+ "Orders per hour           %7.1f +/- %.1f    %7.1f +/- %.1f    94.3 / 91.6%n"
	+ "Exchanges per pick        %7.3f +/- %.3f  %7.3f +/- %.3f   n/a (run length unreported)%n"
	+ "Avg detection time (s)    %7.3f +/- %.3f  %7.3f +/- %.3f   3.91 / 4.29%n"
	+ "Gripper exchanges         %7.0f +/- %.0f     %7.0f +/- %.0f     1320 / 970%n"
	+ "Exchange reduction: %.1f %% (paper 26.5 %%) | cycle-time reduction: %.1f %% (paper 2.9 %%)",
	n, uiSeed, uiSeed + n - 1,
	cmpMean[0][0], cmpHalf[0][0], cmpMean[0][1], cmpHalf[0][1],
	cmpMean[1][0], cmpHalf[1][0], cmpMean[1][1], cmpHalf[1][1],
	cmpMean[2][0], cmpHalf[2][0], cmpMean[2][1], cmpHalf[2][1],
	cmpMean[3][0], cmpHalf[3][0], cmpMean[3][1], cmpHalf[3][1],
	cmpMean[4][0], cmpHalf[4][0], cmpMean[4][1], cmpHalf[4][1],
	cmpMean[5][0], cmpHalf[5][0], cmpMean[5][1], cmpHalf[5][1],
	100 * (cmpMean[5][0] - cmpMean[5][1]) / cmpMean[5][0], 100 * (cmpMean[0][0] - cmpMean[0][1]) / cmpMean[0][0]);
traceln(batchText);
try {
	java.nio.file.Path dir = java.nio.file.Paths.get(resultsFolder);
	java.nio.file.Files.createDirectories(dir);
	for (int s = 0; s < 2; s++) {
		java.util.List<String> l = new java.util.ArrayList<String>();
		l.add("replication," + RunResult.csvHeader());
		for (int i = 0; i < n; i++) l.add((i + 1) + "," + r[s][i].csvRow());
		java.nio.file.Files.write(dir.resolve(s == 0 ? "anylogic_strategy1_results.csv" : "anylogic_strategy2_results.csv"), l, java.nio.charset.StandardCharsets.UTF_8);
	}
	traceln("Replication results written to " + dir.toAbsolutePath());
} catch (Exception ex) {
	traceln("Could not write replication results: " + ex);
}""")
func("runSensitivityExperiment", None, [], r"""// Experiment 4 (beyond the paper): one-factor-at-a-time sweeps, paired replications.
SimConfig base = buildConfig();
int n = Math.max(2, Math.min(numReplications, 10));
StringBuilder b = new StringBuilder("factor,level,strategy,avg_item_cycle_time_s,ci95,gripper_exchanges,avg_detection_time_s\n");
StringBuilder v = new StringBuilder("Sensitivity (" + n + " paired runs per level): mean item cycle time (s)  S1 | S2\n");
String[] names = {"exchange time (s)", "pick+transfer time (s)", "detection time scale", "conveyor speed (m/s)", "totes in loop"};
double[][] levels = {{0, 5, 10, 15, 20}, {6, 8, 10, 12}, {0.5, 1.0, 1.5}, {0.1, 0.25, 0.5, 1.0}, {1, 2, 3, 5}};
for (int f = 0; f < names.length; f++) {
	v.append(names[f]).append(":");
	for (double lv : levels[f]) {
		SimConfig c = base.copy();
		if (f == 0) c.gripperExchangeTime = lv;
		if (f == 1) c.pickTransferTime = lv;
		if (f == 2) for (int g = 0; g < 3; g++) for (int m = 0; m < 3; m++) { c.detection.timeMean[g][m] *= lv; c.detection.timeSd[g][m] *= lv; }
		if (f == 3) { c.skuConveyorSpeed = lv; c.orderConveyorSpeed = lv; }
		if (f == 4) c.maxTotesInbound = (int) lv;
		RunResult[][] r = runPairedReplications(c, n, uiSeed);
		double[] ct = new double[2];
		for (int s = 0; s < 2; s++) {
			double[] x = new double[n], e = new double[n], d = new double[n];
			for (int i = 0; i < n; i++) { x[i] = r[s][i].avgItemCycleTime; e[i] = r[s][i].gripperExchanges; d[i] = r[s][i].avgDetectionTime; }
			double[] q = meanSdCi(x);
			ct[s] = q[0];
			b.append(names[f]).append(',').append(lv).append(',').append(s == 0 ? "MIN_DETECTION_TIME" : "MIN_GRIPPER_EXCHANGES").append(',')
				.append(f4(q[0])).append(',').append(f4(q[2])).append(',').append(f4(meanSdCi(e)[0])).append(',').append(f4(meanSdCi(d)[0])).append('\n');
		}
		v.append(String.format(java.util.Locale.ROOT, "  %s: %.1f|%.1f", lv, ct[0], ct[1]));
	}
	v.append('\n');
}
batchText = v.toString();
traceln(batchText);
try {
	java.nio.file.Path dir = java.nio.file.Paths.get(resultsFolder);
	java.nio.file.Files.createDirectories(dir);
	java.nio.file.Files.write(dir.resolve("anylogic_sensitivity_results.csv"), b.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));
} catch (Exception ex) {
	traceln("Could not write sensitivity results: " + ex);
}""")
func("resetSimulationStatistics", None, [], "// Statistics live inside the station; a reset starts a new station with the current settings.\nresetSimulation();")

STARTUP = r"""// Copy experiment parameters into the run-time UI variables, then start.
uiStrategy = strategyNumber == 2 ? 1 : 0;
uiSeed = randomSeed;
uiNumOrders = numOrders;
uiExchangeTime = gripperExchangeTime;
uiPickTime = pickTransferTime;
uiConveyorSpeed = skuConveyorSpeed;
uiMaxTotes = maxTotesInbound;
uiDetScale = detectionTimeScale;
uiRetry = detectionRetryEnabled;
if (experimentMode == 1) {
	runComparativeExperiment();
	viewResults.navigateTo();
} else if (experimentMode == 2) {
	runSensitivityExperiment();
	viewResults.navigateTo();
}
resetSimulation();"""
CODE["stmts"].append(STARTUP)

EVENTS = [("animationTick", "animationStep", "updateAnimation();")]
DYN_EVENTS = [("EngineTick", [("gen", "int")], "onEngineTick(gen);")]
CODE["stmts"].append("onEngineTick(gen);")  # checked inside a method with an int gen parameter

# ======================================================================================
# PRESENTATION
# ======================================================================================
P = []
# ---------- view 1: station (2D, also rendered in 3D) ----------
P.append(rect("floor", 20, 20, 740, 600, C["floor"], line=C["border"], z=-1, zh=1))
P.append(text("titleStation", 30, -40, "Robotic bin-picking station (Marolt et al., 2025, Figure 1)", size=18, style=1))
P.append(text("statusLine", 30, -14, "status", size=11, color=C["grey"], code="statusText"))
# AS/RS
P.append(rect("asrsOut", 80, 25, 80, 40, C["asrs"], z=0, zh=60))
P.append(text("asrsOutTxt", 120, 34, "AS/RS out", size=10, color=C["white"], align="CENTER"))
P.append(rect("asrsIn", 600, 25, 80, 40, C["asrs"], z=0, zh=60))
P.append(text("asrsInTxt", 640, 34, "AS/RS in", size=10, color=C["white"], align="CENTER"))
P.append(text("seqArrow", 150, 90, "SKU sequence ↓", size=10, color=C["grey"]))
P.append(text("retArrow", 548, 90, "↑ return", size=10, color=C["grey"]))
# SKU conveyor loop (StationLayout.LOOP)
loop = [(120, 60), (120, 250), (200, 330), (560, 330), (640, 250), (640, 60)]
P.append(polyline("skuConveyor", 0, 0, loop, C["conveyor"], lw=34, z=0, zh=8))
P.append(rect("pickPosition", 360, 312, 40, 36, None, line=C["yellow"], z=8, zh=0, lw=3))
P.append(text("pickPosTxt", 380, 352, "picking position", size=9, color=C["grey"], align="CENTER"))
# camera and detection cone
P.append(rect("cameraBody", 368, 238, 24, 18, C["camera"], z=120, zh=14))
P.append(rect("cameraMast", 377, 226, 6, 12, C["grey"], z=0, zh=134))
P.append(text("cameraTxt", 400, 232, "Camera (Pickit M-HD2)", size=10))
P.append(text("cameraMode", 400, 246, "mode", size=10, color=C["grey"], code='"detection: " + detectionModeName()'))
P.append(polyline("detectionCone", 0, 0, [(380, 256), (356, 318), (404, 318)], C["yellow"], lw=1, fill=C["cone"], closed=True, z=60, zh=0,
                  visible="station != null && station.robot.state == RobotState.DETECTING"))
# order conveyor
P.append(rect("orderConveyor", 70, 530, 640, 30, C["order_conv"], z=0, zh=8))
P.append(text("orderConvTxt", 76, 566, "Order tote conveyor → completed orders", size=10, color=C["grey"]))
for s, x in enumerate([250, 380, 510]):
    P.append(rect(f"slotMark{s}", x - 32, 528, 64, 34, None, line=C["border"], z=8, lw=2))
    P.append(text(f"slotTxt{s}", x, 590, f"position {s + 1}", size=9, color=C["grey"], align="CENTER"))
# tool exchange system
P.append(rect("tesRack", 530, 395, 80, 50, C["tes"], line=C["border"], z=0, zh=40))
P.append(text("tesTxt", 570, 452, "Tool Exchange System", size=9, color=C["grey"], align="CENTER"))
for g in range(3):
    P.append(rect(f"tesGripper{g}", 538 + 24 * g, 405, 16, 30, [C["grip0"], C["grip1"], C["grip2"]][g], z=40, zh=20,
                  visible=f"station == null || station.tes.mounted != {g}"))
P.append(text("tesLegend", 618, 392, "2F  red\nSG  purple\nVAC orange", size=9, color=C["grey"]))
# robot (generic articulated arm, UR5e substitute)
P.append(oval("robotBase", 380, 430, 24, 24, C["robot_dark"], z=0, zh=40))
P.append(group("robotLink1", 380, 430, [rect("link1Body", 0, -7, 100, 14, C["robot"], z=40, zh=14)]))
P.append(group("robotLink2", 480, 430, [rect("link2Body", 0, -6, 100, 12, C["robot"], z=54, zh=12)]))
P.append(group("robotTool", 380, 370, [rect("toolBody", -9, -9, 18, 18, C["grip1"], z=20, zh=34,
                                            fill_code="gripperColor(station == null ? -1 : station.tes.mounted)")]))
P.append(group("carriedItem", 380, 370, [oval("itemBody", 0, 0, 7, 7, C["item"], z=10, zh=10)], ))
P.append(text("robotTxt", 190, 440, "UR5e robot\n(generic arm)", size=10, color=C["grey"]))
# SKU totes pool and order totes
for i in range(8):
    P.append(group(f"skuTote{i}", -100, -100, [
        rect(f"skuToteBox{i}", -15, -12, 30, 24, C["sku"], line=C["black"], z=8, zh=18, fill_code=f"toteColor({i})"),
        text(f"skuToteTxt{i}", 0, -5, "", size=8, align="CENTER", code=f"toteLabel({i})")]))
for s in range(3):
    P.append(group(f"orderTote{s}", -100, -100, [
        rect(f"orderToteBox{s}", -28, -14, 56, 28, C["order"], line=C["black"], z=8, zh=20),
        text(f"orderToteTxt{s}", 0, -26, "", size=9, align="CENTER", code=f"orderLabel({s})")]))

# ---------- robot state diagram (Figure 2, centre column) ----------
STATE_LABELS = ["Idle", "Waiting for SKU tote", "Checking compatibility", "Selecting gripper", "Moving to TES", "Exchanging gripper",
                "Returning from TES", "Item detection", "Select best pick", "Picking item", "Transferring item", "Placing item",
                "Return arm to idle", "Finished"]
P.append(text("stateTitle", 800, -40, "Robot statechart (live, driven by the kernel's RobotState)", size=14, style=1))
for k, lab in enumerate(STATE_LABELS):
    col, row = divmod(k, 7)
    x, y = 800 + col * 190, -10 + row * 44
    P.append(rect(f"state{k}", x, y, 175, 32, C["panel"], line=C["border"], mode="SHAPE_DRAW_2D", fill_code=f"stateColor({k})"))
    P.append(text(f"stateTxt{k}", x + 87, y + 8, lab, size=10, align="CENTER"))

# ---------- dashboard ----------
DX, DY = 800, 320
P.append(text("dashTitle", DX, DY - 10, "Dashboard", size=14, style=1))
tiles = [("Strategy", '(station == null ? "-" : station.cfg.strategy.label)'),
         ("Simulation clock", 'String.format(java.util.Locale.ROOT, "%.0f s (%.2f h)", time() - engineT0, (time() - engineT0) / 3600)'),
         ("Mounted gripper", "mountedGripperName()"),
         ("Detection mode", "detectionModeName()"),
         ("Robot state", '(station == null ? "-" : station.robot.state.label)'),
         ("Items picked", "kpiText(0)"), ("Orders completed", "kpiText(1)"),
         ("Avg item cycle time", "kpiText(2)"), ("Orders per hour", "kpiText(3)"), ("Items per hour", "kpiText(4)"),
         ("Gripper exchanges", "kpiText(5)"), ("Avg detection time", "kpiText(6)"), ("Total exchange time", "kpiText(7)"),
         ("Robot utilisation", "kpiText(8)"), ("Waiting for SKU totes", "kpiText(9)"),
         ("Detection failures / retries", 'kpiText(10) + " / " + kpiText(11)'),
         ("WIP: active orders / totes", 'kpiText(12) + " / " + kpiText(13)'), ("Pending item requests", "kpiText(14)")]
for i, (lab, expr) in enumerate(tiles):
    col, row = divmod(i, 9)
    x, y = DX + col * 290, DY + 20 + row * 30
    P.append(text(f"kpiLabel{i}", x, y, lab, size=11, color=C["grey"]))
    P.append(text(f"kpiValue{i}", x + 150, y, "-", size=11, style=1, code=expr))
CY = DY + 300
P.append(text("ctrlTitle", DX, CY, "Controls (settings apply on 'Apply & restart')", size=14, style=1))
P.append(text("ctrlStrat", DX, CY + 28, "Strategy", size=11))
P.append(radio("strategyRadio", DX, CY + 46, 260, 44, ["1: Minimal detection time", "2: Minimal gripper exchanges"], "uiStrategy"))
fields = [("Random seed", "uiSeed", 0, None), ("Number of orders", "uiNumOrders", 1, None), ("Exchange time (s)", "uiExchangeTime", 0, None),
          ("Pick+transfer time (s)", "uiPickTime", 0, None), ("Conveyor speed (m/s)", "uiConveyorSpeed", 0.01, None),
          ("SKU totes in loop", "uiMaxTotes", 1, None), ("Detection time scale", "uiDetScale", 0.01, None)]
for i, (lab, link, mn, mx) in enumerate(fields):
    y = CY + 100 + i * 28
    P.append(text(f"fieldLbl{i}", DX, y + 4, lab, size=11))
    P.append(editbox(f"field{i}", DX + 160, y, 90, link, mn, mx))
P.append(checkbox("retryCheck", DX, CY + 100 + 7 * 28, 260, "Detection retry (extension, not in paper)", "uiRetry"))
BX = DX + 290
btns = [("apply", "Apply & restart", "resetSimulation();\nrunSimulation();"),
        ("pause", "Pause", "pauseSimulation();"), ("run", "Run", "runSimulation();"),
        ("speed1", "Speed x1", "getEngine().setRealTimeScale(1);"), ("speed10", "Speed x10", "getEngine().setRealTimeScale(10);"),
        ("speed100", "Speed x100", "getEngine().setRealTimeScale(100);"), ("speed1000", "Speed x1000", "getEngine().setRealTimeScale(1000);"),
        ("export", "Export results", "exportSimulationResults();"),
        ("batchCmp", "Run comparative (batch)", "runComparativeExperiment();\nviewResults.navigateTo();"),
        ("batchSens", "Run sensitivity (batch)", "runSensitivityExperiment();\nviewResults.navigateTo();")]
for i, (nm, lab, code) in enumerate(btns):
    col, row = divmod(i, 5)
    P.append(button(nm, BX + col * 190, CY + 28 + row * 34, 180, 28, lab, code))
# navigation
NAV = [("navStation", "Station 2D", "viewStation.navigateTo();"), ("nav3d", "3D view", "view3D.navigateTo();"),
       ("navDash", "Dashboard & charts", "viewDashboard.navigateTo();"), ("navResults", "Results", "viewResults.navigateTo();")]
for i, (nm, lab, code) in enumerate(NAV):
    P.append(button(nm, 30 + i * 150, -80, 140, 26, lab, code, fill=argb(210, 225, 245)))
    P.append(button(nm + "D", 800 + i * 150, -80, 140, 26, lab, code, fill=argb(210, 225, 245)))

# ---------- charts (dashboard, right column) ----------
GX, GY = 800, 1080
P.append(text("chartTitle", GX, GY - 30, "Live charts", size=14, style=1))
P.append(timeplot("plotProgress", GX, GY, 560, 230, [("Items picked", "kpi(0)", C["robot"]), ("Orders completed", "kpi(1)", C["grip2"]),
                                                     ("Gripper exchanges", "kpi(5)", C["grip0"])]))
P.append(timeplot("plotThroughput", GX + 580, GY, 560, 230, [("Items per hour", "kpi(4)", C["robot"]), ("Orders per hour", "kpi(3)", C["grip2"])]))
P.append(barchart("chartActivity", GX, GY + 250, 560, 230, [("Detection", "robotActivity(0)", argb(31, 119, 180)),
                                                           ("Pick/transfer/place", "robotActivity(1)", argb(44, 160, 44)),
                                                           ("Gripper exchange", "robotActivity(2)", C["grip0"]),
                                                           ("Return to idle", "robotActivity(3)", argb(127, 127, 127)),
                                                           ("Waiting for tote", "robotActivity(4)", argb(188, 189, 34)),
                                                           ("Idle", "robotActivity(5)", argb(200, 200, 200))]))
P.append(barchart("chartGrippers", GX + 580, GY + 250, 560, 230,
                  [("2F picks", "(station == null ? 0 : station.stats.picksByGripper[0])", C["grip0"]),
                   ("SG picks", "(station == null ? 0 : station.stats.picksByGripper[1])", C["grip1"]),
                   ("VAC picks", "(station == null ? 0 : station.stats.picksByGripper[2])", C["grip2"])]))
P.append(text("chartNote", GX, GY + 490, "Charts sample the kernel every 60 s (time plots) or 5 s (bar charts) of model time.", size=10, color=C["grey"]))

# ---------- results view (batch experiments) ----------
RX, RY = 2200, 0
P.append(text("resTitle", RX, RY - 40, "Comparative experiment vs Table 1 (Marolt et al., 2025)", size=16, style=1))
P.append(button("resRunCmp", RX, RY - 10, 220, 28, "Run comparative (batch)", "runComparativeExperiment();"))
P.append(button("resRunSens", RX + 230, RY - 10, 220, 28, "Run sensitivity (batch)", "runSensitivityExperiment();"))
P.append(button("resBack", RX + 460, RY - 10, 160, 28, "Back to station", "viewStation.navigateTo();"))
P.append(text("batchResult", RX, RY + 30, "", size=12, code="batchText"))
P.append(barchart("cmpCycle", RX, RY + 260, 380, 240, [("Min. detection (sim)", "cmpMean[0][0]", argb(31, 111, 180)),
                                                      ("Min. exchanges (sim)", "cmpMean[0][1]", argb(217, 98, 43)),
                                                      ("Min. detection (paper)", "39.31", argb(150, 180, 210)),
                                                      ("Min. exchanges (paper)", "38.17", argb(240, 180, 150))]))
P.append(text("cmpCycleT", RX, RY + 245, "Average item cycle time (s)", size=11, style=1))
P.append(barchart("cmpDet", RX + 400, RY + 260, 380, 240, [("Min. detection (sim)", "cmpMean[4][0]", argb(31, 111, 180)),
                                                          ("Min. exchanges (sim)", "cmpMean[4][1]", argb(217, 98, 43)),
                                                          ("Min. detection (paper)", "3.91", argb(150, 180, 210)),
                                                          ("Min. exchanges (paper)", "4.29", argb(240, 180, 150))]))
P.append(text("cmpDetT", RX + 400, RY + 245, "Average detection time (s)", size=11, style=1))
P.append(barchart("cmpExch", RX + 800, RY + 260, 380, 240, [("Min. detection (sim)", "cmpMean[3][0]", argb(31, 111, 180)),
                                                           ("Min. exchanges (sim)", "cmpMean[3][1]", argb(217, 98, 43))]))
P.append(text("cmpExchT", RX + 800, RY + 245, "Gripper exchanges per picked item", size=11, style=1))
P.append(barchart("cmpTput", RX + 1200, RY + 260, 380, 240, [("Min. detection (sim)", "cmpMean[1][0]", argb(31, 111, 180)),
                                                           ("Min. exchanges (sim)", "cmpMean[1][1]", argb(217, 98, 43)),
                                                           ("Paper 'orders/h' (S1)", "94.3", argb(150, 180, 210)),
                                                           ("Paper 'orders/h' (S2)", "91.6", argb(240, 180, 150))]))
P.append(text("cmpTputT", RX + 1200, RY + 245, "Picked items per hour", size=11, style=1))
P.append(text("resNote", RX, RY + 520,
              "Published values are shown exactly as printed. Simulated values come only from simulated events.\n"
              "The paper's 'orders per hour' row equals 3600 / cycle time of the other column (see Validation_Report.md).",
              size=10, color=C["grey"]))

# ---------- 3D ----------
P.append(camera3d("camera3d", 380, 1000, 520, 40.0, 0.0))
P.append(window3d("window3d", 0, 700, 1000, 560, "camera3d"))
P.append(text("title3d", 10, 670, "3D view (drag to rotate, wheel to zoom). Generic arm stands in for the UR5e.", size=12))

AREAS = [area("viewStation", 0, -90, 1950, 1000, "Station 2D"), area("view3D", 0, 650, 1000, 620, "3D view"),
         area("viewDashboard", 780, -90, 1200, 1700, "Dashboard & charts"), area("viewResults", 2180, -60, 1620, 640, "Results")]


# ======================================================================================
# ASSEMBLY
# ======================================================================================
def core_code():
    src = open(CORE, encoding="utf-8").read()
    m = re.search(r"// BEGIN-CORE\n(.*)// END-CORE", src, re.S)
    return "// ===== Kernel inserted verbatim from model/java/BinPickingCore.java by tools/build_alp.py =====\n" + m.group(1)


IMPORTS = """import java.io.Serializable;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.PriorityQueue;
import java.util.Random;"""


def main_class_xml():
    y = 0
    vx = []
    for (n, t, d, e, _) in PARAMS:
        vx.append(param_xml(n, t, d, e, y)); y += 25
    y = 0
    for (n, t, i) in VARS:
        vx.append(var_xml(n, t, i, y)); y += 25
    ev = "".join(cyclic_event_xml(n, p, a, 900 + 30 * k) for k, (n, p, a) in enumerate(EVENTS))
    dev = "".join(dynamic_event_xml(n, ps, a, 960 + 30 * k) for k, (n, ps, a) in enumerate(DYN_EVENTS))
    fx = "".join(func_xml(n, r, ps, b, 30 * k) for k, (n, r, ps, b) in enumerate(FUNCS))
    conn_id = nid()
    level_id = nid()
    s = f"""<ActiveObjectClass>
<Id>{MAIN_ID}</Id>
<Name>{cdata('Main')}</Name>
<AdditionalClassCode>{cdata(core_code())}</AdditionalClassCode>
<Import>{cdata(IMPORTS)}</Import>
<StartupCode>{cdata(STARTUP)}</StartupCode>
<Generic>false</Generic>
<GenericParameter>
<Id>{nid()}</Id>
<Name>{cdata('1765000000003')}</Name>
<GenericParameterValue Class="CodeValue">
<Code>{cdata('T')}</Code>
</GenericParameterValue>
<GenericParameterLabel>{cdata('Generic parameters:')}</GenericParameterLabel>
</GenericParameter>
<FlowChartsUsage>ENTITY</FlowChartsUsage>
<SamplesToKeep>100</SamplesToKeep>
<LimitNumberOfArrayElements>false</LimitNumberOfArrayElements>
<ElementsLimitValue>100</ElementsLimitValue>
<MakeDefaultViewArea>true</MakeDefaultViewArea>
<SceneGridColor/>
<SceneBackgroundColor/>
<SceneSkybox>null</SceneSkybox>
<AgentProperties>
<EnvironmentDefinesInitialLocation>true</EnvironmentDefinesInitialLocation>
<RotateAnimationTowardsMovement>true</RotateAnimationTowardsMovement>
<RotateAnimationVertically>false</RotateAnimationVertically>
<VelocityCode Class="CodeUnitValue">
<Code>{cdata('10')}</Code>
<Unit Class="SpeedUnits">{cdata('MPS')}</Unit>
</VelocityCode>
<PhysicalLength Class="CodeUnitValue">
<Code>{cdata('1')}</Code>
<Unit Class="LengthUnits">{cdata('METER')}</Unit>
</PhysicalLength>
<PhysicalWidth Class="CodeUnitValue">
<Code>{cdata('1')}</Code>
<Unit Class="LengthUnits">{cdata('METER')}</Unit>
</PhysicalWidth>
<PhysicalHeight Class="CodeUnitValue">
<Code>{cdata('1')}</Code>
<Unit Class="LengthUnits">{cdata('METER')}</Unit>
</PhysicalHeight>
</AgentProperties>
<EnvironmentProperties>
<EnableSteps>false</EnableSteps>
<StepDurationCode Class="CodeUnitValue">
<Code>{cdata('1.0')}</Code>
<Unit Class="TimeUnits">{cdata('SECOND')}</Unit>
</StepDurationCode>
<SpaceType>CONTINUOUS</SpaceType>
<WidthCode>{cdata('500')}</WidthCode>
<HeightCode>{cdata('500')}</HeightCode>
<ZHeightCode>{cdata('0')}</ZHeightCode>
<ColumnsCountCode>{cdata('100')}</ColumnsCountCode>
<RowsCountCode>{cdata('100')}</RowsCountCode>
<NeigborhoodType>MOORE</NeigborhoodType>
<LayoutType>USER_DEF</LayoutType>
<NetworkType>USER_DEF</NetworkType>
<ConnectionsPerAgentCode>{cdata('2')}</ConnectionsPerAgentCode>
<ConnectionsRangeCode>{cdata('50')}</ConnectionsRangeCode>
<NeighborLinkFractionCode>{cdata('0.95')}</NeighborLinkFractionCode>
<MCode>{cdata('10')}</MCode>
</EnvironmentProperties>
<DatasetsCreationProperties>
<AutoCreate>false</AutoCreate>
<Id>{nid()}</Id>
<OccurrenceAtTime>true</OccurrenceAtTime>
<OccurrenceDate>1765000000000</OccurrenceDate>
<OccurrenceTime Class="CodeUnitValue">
<Code>{cdata('0')}</Code>
<Unit Class="TimeUnits">{cdata('SECOND')}</Unit>
</OccurrenceTime>
<RecurrenceCode Class="CodeUnitValue">
<Code>{cdata('60')}</Code>
<Unit Class="TimeUnits">{cdata('SECOND')}</Unit>
</RecurrenceCode>
</DatasetsCreationProperties>
<ScaleRuler>
<Id>{nid()}</Id>
<Name>{cdata('scale')}</Name>
<X>0</X><Y>-120</Y>
<PublicFlag>false</PublicFlag>
<PresentationFlag>false</PresentationFlag>
<ShowLabel>false</ShowLabel>
<DrawMode>SHAPE_DRAW_2D3D</DrawMode>
<Length>100</Length>
<Rotation>0</Rotation>
<ScaleType>BASED_ON_LENGTH</ScaleType>
<ModelLength>1</ModelLength>
<LengthUnits>METER</LengthUnits>
<Scale>100</Scale>
<InheritedFromParentAgentType>true</InheritedFromParentAgentType>
</ScaleRuler>
<CurrentLevel>{level_id}</CurrentLevel>
<ConnectionsId>{conn_id}</ConnectionsId>
<Variables>
{''.join(vx)}</Variables>
<Events>
{ev}</Events>
<DynamicEvents>
{dev}</DynamicEvents>
<Functions>
{fx}</Functions>
<AgentLinks>
<AgentLink>
<Id>{conn_id}</Id>
<Name>{cdata('connections')}</Name>
<X>-560</X><Y>-60</Y>
<Label><X>15</X><Y>0</Y></Label>
<PublicFlag>false</PublicFlag>
<PresentationFlag>true</PresentationFlag>
<ShowLabel>true</ShowLabel>
<HandleReceiveInConnections>false</HandleReceiveInConnections>
<AgentLinkType>COLLECTION_OF_LINKS</AgentLinkType>
<AgentLinkBidirectional>true</AgentLinkBidirectional>
<MessageType>{cdata('Object')}</MessageType>
<LineStyle>SOLID</LineStyle>
<LineWidth>1</LineWidth>
<LineColor>-16777216</LineColor>
<LineZOrder>UNDER_AGENTS</LineZOrder>
<LineArrow>NONE</LineArrow>
<LineArrowPosition>END</LineArrowPosition>
</AgentLink>
</AgentLinks>

<Presentation>
<Level>
<Id>{level_id}</Id>
<Name>{cdata('level')}</Name>
<X>0</X><Y>0</Y>
<Label><X>10</X><Y>0</Y></Label>
<PublicFlag>true</PublicFlag>
<PresentationFlag>true</PresentationFlag>
<ShowLabel>false</ShowLabel>
<DrawMode>SHAPE_DRAW_2D3D</DrawMode>
<Z>0</Z>
<LevelVisibility>DIM_NON_CURRENT</LevelVisibility>

<Presentation>
{''.join(P)}</Presentation>

</Level>
</Presentation>
<Areas>
{''.join(AREAS)}</Areas>

</ActiveObjectClass>
"""
    return s


def experiment_xml(name, title, overrides, mode="realTimeScaled", scale=20.0):
    params = ""
    for (n, t, d, e, _) in PARAMS:
        v = overrides.get(n, d)
        params += f"<Parameter>\n<ParameterName>{cdata(n)}</ParameterName>\n<ParameterValue Class=\"CodeValue\">\n<Code>{cdata(v)}</Code>\n</ParameterValue>\n</Parameter>\n"
    pres = text(name + "Title", 50, 40, title, size=18, style=1) + text(
        name + "Desc", 50, 80,
        "Reconstruction of Marolt, Bencak, Mambayil & Lerher (2025), IFAC-PapersOnLine 59-10, 1998-2003.\n"
        "Press Run. Parameters can be changed on the Main agent's experiment page or in the model's controls.\n"
        "Results are written to ../results (relative to the model folder).", size=12, color=C["grey"])
    return f"""<SimulationExperiment ActiveObjectClassId="{MAIN_ID}">
<Id>{nid()}</Id>
<Name>{cdata(name)}</Name>
<CommandLineArguments>{cdata('')}</CommandLineArguments>
<MaximumMemory>1024</MaximumMemory>
<RandomNumberGenerationType>fixedSeed</RandomNumberGenerationType>
<CustomGeneratorCode>new Random()</CustomGeneratorCode>
<SeedValue>1</SeedValue>
<SelectionModeForSimultaneousEvents>LIFO</SelectionModeForSimultaneousEvents>
<VmArgs>{cdata('')}</VmArgs>
<LoadRootFromSnapshot>false</LoadRootFromSnapshot>

<Presentation>
{pres}</Presentation>

<Parameters>
{params}</Parameters>
<PresentationProperties>
<EnableZoomAndPanning>true</EnableZoomAndPanning>
<ExecutionMode>{cdata(mode)}</ExecutionMode>
<Title>{cdata('Robotic bin picking : ' + name)}</Title>
<EnableDeveloperPanel>true</EnableDeveloperPanel>
<ShowDeveloperPanelOnStart>false</ShowDeveloperPanelOnStart>
<RealTimeScale>{scale}</RealTimeScale>
</PresentationProperties>
<ModelTimeProperties>
<StopOption>{cdata('Never')}</StopOption>
<InitialDate>{cdata('1765000000000')}</InitialDate>
<InitialTime>{cdata('0.0')}</InitialTime>
<FinalDate>{cdata('1765086400000')}</FinalDate>
<FinalTime>{cdata('86400.0')}</FinalTime>
</ModelTimeProperties>
<BypassInitialScreen>false</BypassInitialScreen>
</SimulationExperiment>
"""


CONVERTERS = """9f7858c9-b2c8-4ead-9244-fd08833f642b 404652e6-561a-404c-aab2-ab7415f40ef5 6fd6cd57-6dfe-4fc6-be0b-c74065351957 3325dc48-3ad4-41e3-836f-dfd0e98fe1ed
3f69ef3d-706e-41a6-8af0-11658c5eef68 3f6fe405-e047-4304-91d6-6eee206d1106 820d2b51-5b4a-48e7-b0b6-e46418e3c0f2 630818fa-8975-4b70-976f-03180dce01db
7c7e471c-004e-495e-a4ad-d840620ab38e 3e38ff63-1f70-4ec0-b42c-e879b146785d b1eb86e4-14b3-405c-8257-56b80f1b485d d55f9fb6-86bb-45ea-9db1-79cecfa0ce91
ab77aafd-8f02-4354-b789-928d45b1f73c e4f14fd7-1c4a-42e9-b91d-db2415f475db 6d208120-6c7a-45a6-b411-402f18890d9b 1816cdd0-177c-4973-9e88-dd8b95318556
5c23f62f-06dc-46ad-8ead-688ec434e3e5 5c7d7990-3f35-41eb-ae16-d0c16098acc6 02a16c52-a834-4f30-b6af-a6aee51a294e f0988929-2718-4984-a1b6-c1f2ce152f1f
1c9d9cfe-ea2b-43f9-8f62-dc31d8ed3ae1 34cb742a-8ba4-47a7-87e6-f2685fe69e97 4fe10751-c399-4752-94b7-30113ad45070 c13fe5ac-6466-446e-886a-12df1431b1eb
714f9ca2-426e-4bff-8569-2d18f58fdcf8 045aeb5f-1087-4ac7-9702-a49404e7f7e8 840e9a0a-de98-4b7d-a172-f9bbda2d6b98 e342358b-75ed-4812-9376-6043fb6cb473
f3d5ccdc-1bb3-466f-871d-f6b92a26cbb4 59acb6fb-561c-4038-b722-a596a748b3c7 be7e6726-05c0-4228-821d-a8df91aeb5bc df4a6a60-9ce8-4c6c-91c0-ad5a5d732259
47491eb9-4606-42bd-8399-125a2b95fded 9b2d1306-5d19-439a-8f2c-b144dd7e22fa ef421152-8732-4f97-9acb-c8e9a6890d5e d48f8080-25b1-44f5-8322-7bf2712ff974
6c4de826-daad-4cd4-b703-51dfe803e822 01af22d6-6889-4e98-a3df-e6eddc40fc92 ea3b3dbe-cca2-4bde-957b-feaef7e18789 e737c8c6-b526-4f88-b89e-554e205b0614
efd24e87-d7f7-425f-9cb0-3ee17c7b2116 a62607e6-047e-4910-a1ec-5426bf9283b5 64dceb5b-de05-47c7-8e40-e9b293e80d75 8d51c652-6aee-4de8-ba03-47b289a13ec5
51d7b5ce-5664-4750-b1a0-fabcdc31e49a 6522e3af-aa9e-421c-b667-e11db73cd8ca 9ac073a0-7abf-4dff-826f-9c44d4780590 2da9c21c-adc7-405a-a36e-46fbd9dfcd42
fe4d1053-9c84-4221-bac7-cb489a7064ff 1f005f88-e6d7-4bdc-81fa-3acf4c89cf64 42dc5a7c-d7b1-4653-92b9-9359b46cc2d4 e25721a9-34f9-479c-a4c3-31f5ec9e117d
506d1de3-06df-4131-9e88-e43f1768e3d8 e6625695-25a2-43d0-9056-1e9a1a594b1e 91990287-4edf-4e38-aa6c-66d0e906807b 2216cdd0-177c-5678-9e88-dd8b95312234
1737c8c6-b526-4dd8-589e-ee4e205b06f4 6a43bef6-8b70-4253-a828-82c3ab399655 0a27038a-0f3a-48bb-b235-4a44066a1402""".split()


def build_alp():
    main = main_class_xml()
    exps = (experiment_xml("Exp1_MinDetectionTime", "Experiment 1: Minimal detection time strategy", {"strategyNumber": "1"})
            + experiment_xml("Exp2_MinGripperExchanges", "Experiment 2: Minimal number of gripper exchanges strategy", {"strategyNumber": "2"})
            + experiment_xml("Exp3_Comparative", "Experiment 3: Comparative analysis (paired replications)", {"experimentMode": "1"})
            + experiment_xml("Exp4_Sensitivity", "Experiment 4: Sensitivity analysis (beyond the paper)", {"experimentMode": "2", "numReplications": "10"}))
    desc = ("Discrete-event reconstruction of the robotic order-picking station of Marolt, Bencak, Mambayil & Lerher (2025), "
            "'Robotic Bin Picking with Adaptive Detection Time and Multi-Gripper Coordination', IFAC-PapersOnLine 59-10, 1998-2003, "
            "doi:10.1016/j.ifacol.2025.09.336. Simulation kernel: Main's Additional class code (from model/java/BinPickingCore.java). "
            "See documentation/ for parameter traceability, assumptions and validation.")
    conv = "\n".join(f"\t<Uuid>{u}</Uuid>" for u in CONVERTERS)
    doc = f"""<?xml version="1.0" encoding="UTF-8"?>
<!--
*************************************************
	         AnyLogic Project File
*************************************************
-->
<AnyLogicWorkspace WorkspaceVersion="1.9" AnyLogicVersion="8.9.7.202512121159" AlpVersion="8.9.7">
<Model>
<Id>{MODEL_ID}</Id>
<Name>{cdata('RoboticBinPicking')}</Name>
<Description>{cdata(desc)}</Description>
<EngineVersion>6</EngineVersion>
<JavaPackageName>{cdata(PKG)}</JavaPackageName>
<ModelTimeUnit>{cdata('Second')}</ModelTimeUnit>
<Folders>
</Folders>
<ActiveObjectClasses>
<!--   =========   Active Object Class   ========  -->
{main}</ActiveObjectClasses>
<DifferentialEquationsMethod>EULER</DifferentialEquationsMethod>
<MixedEquationsMethod>RK45_NEWTON</MixedEquationsMethod>
<AlgebraicEquationsMethod>MODIFIED_NEWTON</AlgebraicEquationsMethod>
<AbsoluteAccuracy>1.0E-5</AbsoluteAccuracy>
<FixedTimeStep>0.001</FixedTimeStep>
<RelativeAccuracy>1.0E-5</RelativeAccuracy>
<TimeAccuracy>1.0E-5</TimeAccuracy>
<InspectionWindowColorTheme>DEFAULT</InspectionWindowColorTheme>
<Frame>
<Id>{nid()}</Id>
<Width>1400</Width>
<Height>800</Height>
</Frame>
<Database>
<Id>{nid()}</Id>
<Logging>false</Logging>
<AutoExport>false</AutoExport>
<ShutdownCompact>false</ShutdownCompact>
<ImportSettings>
</ImportSettings>
<ExportSettings>
</ExportSettings>
</Database>

<RunConfiguration ActiveObjectClassId="{MAIN_ID}">
<Id>{nid()}</Id>
<Name>{cdata('RunConfiguration')}</Name>
<MaximumMemory>1024</MaximumMemory>
<ModelTimeProperties>
<StopOption>{cdata('Never')}</StopOption>
<InitialDate>{cdata('1765000000000')}</InitialDate>
<InitialTime>{cdata('0.0')}</InitialTime>
<FinalDate>{cdata('1765086400000')}</FinalDate>
<FinalTime>{cdata('86400.0')}</FinalTime>
</ModelTimeProperties>
<AnimationProperties>
<StopNever>true</StopNever>
<ExecutionMode>realTimeScaled</ExecutionMode>
<RealTimeScale>20.0</RealTimeScale>
<EnableZoomAndPanning>true</EnableZoomAndPanning>
<EnableDeveloperPanel>false</EnableDeveloperPanel>
<ShowDeveloperPanelOnStart>false</ShowDeveloperPanelOnStart>
</AnimationProperties>
<Inputs>
</Inputs>
<Outputs>
</Outputs>
</RunConfiguration>
<Experiments>
<!--   =========   Simulation Experiments   ========  -->
{exps}</Experiments>
<RequiredLibraryReference>
<LibraryName>{cdata('com.anylogic.libraries.modules.markup_descriptors')}</LibraryName>
<VersionMajor>1</VersionMajor>
<VersionMinor>0</VersionMinor>
<VersionBuild>0</VersionBuild>
</RequiredLibraryReference>
</Model>
<ConvertersApplied>
{conv}
</ConvertersApplied>
</AnyLogicWorkspace>
"""
    # pretty-print would alter CDATA whitespace; only validate well-formedness
    xml.dom.minidom.parseString(doc.encode("utf-8"))
    os.makedirs(os.path.dirname(OUT_ALP), exist_ok=True)
    with open(OUT_ALP, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(doc)
    print("wrote", OUT_ALP, len(doc), "bytes")


# ======================================================================================
# STUB COMPILATION HARNESS: every code fragment above is placed in a Java context with the
# same types AnyLogic provides (minimal stubs of the AnyLogic API used), then compiled.
# ======================================================================================
STUB_API = """
class StubEngine { double s = 1; public void setRealTimeScale(double v) { s = v; } public double getRealTimeScale() { return s; } }
class Shape { double x, y, r; boolean v = true; java.awt.Color c;
  public void setX(double a) { x = a; } public void setY(double a) { y = a; } public void setPos(double a, double b) { x = a; y = b; }
  public void setVisible(boolean b) { v = b; } public void setRotation(double a) { r = a; } public void setFillColor(java.awt.Color k) { c = k; } }
class ShapeGroup extends Shape {}
class ShapeRectangle extends Shape {}
class ShapeOval extends Shape {}
class ShapeText extends Shape { public void setText(Object o) {} }
class ShapePolyLine extends Shape {}
class ShapeLine extends Shape {}
class ViewArea { public void navigateTo() {} }
abstract class StubAgent {
  double clock = 0;
  public double time() { return clock; }
  public void traceln(Object o) { System.out.println(o); }
  public void pauseSimulation() {} public void runSimulation() {} public void finishSimulation() {}
  StubEngine eng = new StubEngine();
  public StubEngine getEngine() { return eng; }
}
"""


def build_stub():
    os.makedirs(STUB_DIR, exist_ok=True)
    names = set()
    lines = [IMPORTS, "", STUB_API, "public class Main extends StubAgent {"]
    for (n, t, d, e, _) in PARAMS:
        lines.append(f"  public {t} {n} = {d};")
    for (n, t, i) in VARS:
        lines.append(f"  public {t} {n} = {i};")
    shape_names = re.findall(r"<(Rectangle|Oval|Text|Polyline|Line|Group)>\s*<Id>\d+</Id>\s*<Name><!\[CDATA\[([A-Za-z0-9_]+)\]\]>", "".join(P))
    stype = {"Rectangle": "ShapeRectangle", "Oval": "ShapeOval", "Text": "ShapeText", "Polyline": "ShapePolyLine", "Line": "ShapeLine", "Group": "ShapeGroup"}
    for k, n in shape_names:
        if n not in names:
            names.add(n)
            lines.append(f"  public {stype[k]} {n} = new {stype[k]}();")
    for a in re.findall(r"<Area>\s*<Id>\d+</Id>\s*<Name><!\[CDATA\[([A-Za-z0-9_]+)\]\]>", "".join(AREAS)):
        lines.append(f"  public ViewArea {a} = new ViewArea();")
    lines.append("  public class EngineTick { }")
    lines.append("  public EngineTick create_EngineTick(double dt, int gen) { return new EngineTick(); }")
    for (n, r, ps, b) in FUNCS:
        sig = ", ".join(f"{pt} {pn}" for pn, pt in ps)
        lines.append(f"  public {r or 'void'} {n}({sig}) {{\n{b}\n  }}")
    for i, e in enumerate(CODE["expr_obj"]):
        lines.append(f"  public Object _expr{i}() {{ return {e}; }}")
    for i, e in enumerate(CODE["expr_bool"]):
        lines.append(f"  public boolean _bool{i}() {{ return {e}; }}")
    for i, e in enumerate(CODE["expr_color"]):
        lines.append(f"  public java.awt.Color _color{i}() {{ return {e}; }}")
    for i, s in enumerate(CODE["stmts"]):
        lines.append(f"  public void _stmt{i}(int gen) {{\n{s}\n  }}")
    for (n, t, d, e, _) in PARAMS:   # experiment parameter value codes
        lines.append(f"  public {t} _expParam_{n}() {{ return {d}; }}")
    lines.append(core_code())
    lines.append("""
  /** Smoke test: run the AnyLogic-side functions against the kernel with a simulated clock. */
  public static void main(String[] a) {
    Main m = new Main();
    m.uiNumOrders = 60;
    m.resetSimulation();
    int guard = 0;
    while (m.station != null && !m.station.finished && guard++ < 1000000) {
      double t = m.station.nextEventTime();
      if (Double.isInfinite(t)) break;
      // advance the clock in animation steps, updating shapes as AnyLogic would
      while (m.clock + m.animationStep < m.engineT0 + t) { m.clock += m.animationStep; m.updateAnimation(); for (int k = 0; k < 15; k++) m.kpiText(k); for (int k = 0; k < 6; k++) m.robotActivity(k); }
      m.clock = m.engineT0 + t;
      m.onEngineTick(m.engineGeneration);
    }
    m.updateAnimation();
    for (int i = 0; i < 8; i++) { m.toteLabel(i); m.toteColor(i); }
    for (int s = 0; s < 3; s++) m.orderLabel(s);
    System.out.println("smoke run finished=" + m.station.finished + " status=" + m.statusText);
    m.numReplications = 3;
    m.runComparativeExperiment();
    m.numReplications = 2; m.uiNumOrders = 40;
    m.runSensitivityExperiment();
    m.uiStrategy = 1; m.uiRetry = true; m.datasetFromFile = true; m.datasetFile = a.length > 0 ? a[0] : "missing.csv";
    m.uiNumOrders = 50; m.resetSimulation();
    while (!m.station.finished) { double t = m.station.nextEventTime(); if (Double.isInfinite(t)) break; m.clock = m.engineT0 + t; m.onEngineTick(m.engineGeneration); m.updateAnimation(); }
    System.out.println("second run (strategy 2, retries, CSV dataset) finished=" + m.station.finished + " conservation=" + m.station.verifyConservation());
  }
}""")
    with open(os.path.join(STUB_DIR, "Main.java"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("wrote", os.path.join(STUB_DIR, "Main.java"),
          f"({len(FUNCS)} functions, {len(CODE['expr_obj'])} value expressions, {len(CODE['expr_bool'])} visibility conditions, "
          f"{len(CODE['expr_color'])} colour expressions, {len(CODE['stmts'])} statement blocks)")


if __name__ == "__main__":
    build_alp()
    build_stub()
