"""Record the five locations used to calibrate wght in the proof."""
from fontTools.ttLib import newTable
from fontTools.varLib.models import normalizeValue
from fontTools.misc.fixedTools import floatToFixedToFloat

def apply(font, weights):
    axis, = font['fvar'].axes
    limits = (axis.minValue, axis.defaultValue, axis.maxValue)
    if axis.axisTag != 'wght' or 'avar' in font:
        raise ValueError('Unexpected variation setup')
    if sorted(weights) != sorted(i.coordinates['wght'] for i in font['fvar'].instances):
        raise ValueError('Weight masters and named instances must agree')
    points = [floatToFixedToFloat(normalizeValue(w, limits), 14) for w in weights]
    if len(set(points)) != len(weights) or not {-1, 0, 1}.issubset(points):
        raise ValueError('Check the range and distinct F2DOT14 coordinates')
    table = newTable('avar')
    table.majorVersion, table.minorVersion = 1, 0
    table.segments = {axis.axisTag: {x: x for x in points}}
    font['avar'] = table
