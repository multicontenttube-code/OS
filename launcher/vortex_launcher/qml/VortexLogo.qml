import QtQuick

// Exact 3-blade rotational turbine geometric emblem from VortexOS Console design
Canvas {
    id: logo
    width: 28
    height: 28
    property color accentColor: "#7B6CFF"

    onAccentColorChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()

    onPaint: {
        var ctx = getContext("2d")
        ctx.reset()
        ctx.antialiasing = true
        ctx.translate(width / 2, height / 2)
        var s = Math.min(width, height) / 32.0
        ctx.scale(s, s)
        ctx.fillStyle = accentColor.toString()

        for (var i = 0; i < 3; i++) {
            ctx.save()
            ctx.rotate((i * 120) * Math.PI / 180.0)
            ctx.beginPath()
            ctx.moveTo(0, -15)
            ctx.lineTo(13, -7.5)
            ctx.lineTo(5, -3)
            ctx.lineTo(0, -6)
            ctx.lineTo(-8, -1.5)
            ctx.lineTo(-13, -7.5)
            ctx.closePath()
            ctx.fill()
            ctx.restore()
        }
    }
}
