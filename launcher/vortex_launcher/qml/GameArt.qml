import QtQuick

// Multi-layer atmospheric vector key-art renderer (deep twilight gradient + volumetric glow + layered motifs)
Canvas {
    id: artCanvas
    property string motif: "ring"
    property color artColor: "#4633B8"

    onMotifChanged: requestPaint()
    onArtColorChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()

    onPaint: {
        var ctx = getContext("2d")
        ctx.reset()
        var w = width
        var h = height
        if (w <= 0 || h <= 0) return

        // Deep layered background gradient
        var grad = ctx.createLinearGradient(0, 0, w, h)
        grad.addColorStop(0.0, "#090B1A")
        grad.addColorStop(0.55, Qt.darker(artColor, 1.55).toString())
        grad.addColorStop(1.0, artColor.toString())
        ctx.fillStyle = grad
        ctx.fillRect(0, 0, w, h)

        // Atmospheric radial volumetric bloom
        var bloom = ctx.createRadialGradient(w * 0.72, h * 0.42, 4, w * 0.72, h * 0.42, Math.max(w, h) * 0.52)
        bloom.addColorStop(0.0, "rgba(255,255,255,0.28)")
        bloom.addColorStop(0.45, "rgba(255,255,255,0.06)")
        bloom.addColorStop(1.0, "rgba(0,0,0,0)")
        ctx.fillStyle = bloom
        ctx.fillRect(0, 0, w, h)

        // Match virtual 420x200 coordinate space
        var scale = Math.max(w / 420.0, h / 200.0)
        var ox = (w - 420.0 * scale) / 2.0
        var oy = (h - 200.0 * scale) / 2.0
        ctx.save()
        ctx.translate(ox, oy)
        ctx.scale(scale, scale)

        if (motif === "ring") {
            ctx.strokeStyle = "rgba(255,255,255,0.22)"
            ctx.lineWidth = 1.6
            ctx.beginPath()
            ctx.arc(310, 96, 78, 0, Math.PI * 2)
            ctx.stroke()

            ctx.fillStyle = "rgba(255,255,255,0.18)"
            ctx.beginPath()
            ctx.arc(310, 96, 44, 0, Math.PI * 2)
            ctx.fill()

            ctx.save()
            ctx.translate(310, 96)
            ctx.rotate(-18 * Math.PI / 180.0)
            ctx.scale(125, 26)
            ctx.strokeStyle = "rgba(255,255,255,0.75)"
            ctx.lineWidth = 2.0 / 26.0
            ctx.beginPath()
            ctx.arc(0, 0, 1, 0, Math.PI * 2)
            ctx.stroke()
            ctx.restore()
        } else if (motif === "peak") {
            ctx.fillStyle = "rgba(255,255,255,0.90)"
            ctx.beginPath()
            ctx.arc(318, 48, 22, 0, Math.PI * 2)
            ctx.fill()

            ctx.fillStyle = "rgba(4,5,11,0.82)"
            ctx.beginPath()
            ctx.moveTo(110, 200)
            ctx.lineTo(225, 62)
            ctx.lineTo(280, 124)
            ctx.lineTo(324, 84)
            ctx.lineTo(420, 200)
            ctx.closePath()
            ctx.fill()

            ctx.fillStyle = "rgba(255,255,255,0.85)"
            ctx.beginPath()
            ctx.moveTo(225, 62)
            ctx.lineTo(249, 92)
            ctx.lineTo(228, 86)
            ctx.lineTo(205, 100)
            ctx.closePath()
            ctx.fill()
        } else if (motif === "wing") {
            ctx.fillStyle = "rgba(4,5,11,0.45)"
            ctx.beginPath()
            ctx.moveTo(270, 22); ctx.lineTo(360, 165); ctx.lineTo(180, 165)
            ctx.closePath()
            ctx.fill()

            ctx.strokeStyle = "rgba(255,255,255,0.78)"
            ctx.lineWidth = 2.2
            ctx.beginPath()
            ctx.moveTo(270, 22); ctx.lineTo(328, 118); ctx.lineTo(212, 118)
            ctx.closePath()
            ctx.stroke()
        } else if (motif === "wave") {
            var ys = [108, 136, 164]
            var alphas = [0.78, 0.44, 0.22]
            for (var i = 0; i < ys.length; i++) {
                ctx.strokeStyle = "rgba(255,255,255," + alphas[i] + ")"
                ctx.lineWidth = 3 - i * 0.5
                var y = ys[i]
                ctx.beginPath()
                ctx.moveTo(0, y)
                ctx.quadraticCurveTo(75, y - 42, 150, y)
                ctx.quadraticCurveTo(225, y + 42, 300, y)
                ctx.quadraticCurveTo(375, y - 42, 450, y)
                ctx.stroke()
            }
        } else if (motif === "grid") {
            ctx.strokeStyle = "rgba(255,255,255,0.22)"
            ctx.lineWidth = 1.4
            ctx.beginPath(); ctx.arc(295, 105, 82, 0, Math.PI * 2); ctx.stroke()
            ctx.strokeStyle = "rgba(255,255,255,0.42)"
            ctx.beginPath(); ctx.arc(295, 105, 48, 0, Math.PI * 2); ctx.stroke()
            ctx.fillStyle = "rgba(255,255,255,0.26)"
            ctx.beginPath()
            ctx.moveTo(295, 105)
            ctx.arc(295, 105, 82, -0.65, 0.12)
            ctx.closePath()
            ctx.fill()
        } else if (motif === "mono") {
            ctx.fillStyle = "rgba(255,255,255,0.75)"
            ctx.beginPath(); ctx.arc(218, 60, 14, 0, Math.PI * 2); ctx.fill()

            ctx.fillStyle = "rgba(4,5,11,0.78)"
            ctx.beginPath()
            ctx.moveTo(265, 22); ctx.lineTo(320, 36); ctx.lineTo(320, 178); ctx.lineTo(265, 196)
            ctx.closePath()
            ctx.fill()

            ctx.strokeStyle = "#FFFFFF"
            ctx.lineWidth = 2.4
            ctx.beginPath(); ctx.moveTo(265, 22); ctx.lineTo(265, 196); ctx.stroke()
        } else if (motif === "node") {
            ctx.strokeStyle = "rgba(255,255,255,0.82)"
            ctx.lineWidth = 3.6
            ctx.beginPath()
            ctx.moveTo(155, 148); ctx.lineTo(235, 148); ctx.lineTo(235, 72)
            ctx.lineTo(315, 72); ctx.lineTo(315, 128); ctx.lineTo(392, 128)
            ctx.stroke()

            ctx.fillStyle = "#FFFFFF"
            var pts = [[155, 148], [315, 72], [392, 128]]
            for (var p = 0; p < pts.length; p++) {
                ctx.beginPath(); ctx.arc(pts[p][0], pts[p][1], 7, 0, Math.PI * 2); ctx.fill()
            }
        }
        ctx.restore()
    }
}
