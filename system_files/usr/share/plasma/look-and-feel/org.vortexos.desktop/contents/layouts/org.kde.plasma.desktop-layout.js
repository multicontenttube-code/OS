// VortexOS 2.0 ("Aether Tactile") — KDE Plasma 6 Spatial Glass Layout
// Creates a floating 36px top HUD panel + a centered floating 58px Spine bottom capsule
// pinned with Gaming Mode, Vortex Library, Steam, Heroic, Waydroid, Dolphin, Konsole, and Settings.

var desktopsArray = desktopsForActivity(currentActivity());
for (var j = 0; j < desktopsArray.length; j++) {
    var d = desktopsArray[j];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = Array("Wallpaper", "org.kde.image", "General");
    d.writeConfig("Image", "file:///usr/share/wallpapers/VortexOS/contents/images/nexus-dark.png");
}

// 1. Floating Translucent Top HUD Panel (36px, Aether Tactile floating pill aesthetic)
var topPanel = new Panel;
topPanel.location = "top";
topPanel.height = 36;
topPanel.floating = true;
topPanel.hiding = "none";

var kicker = topPanel.addWidget("org.kde.plasma.kickoff");
kicker.currentConfigGroup = ["General"];
kicker.writeConfig("icon", "vortexos");

topPanel.addWidget("org.kde.plasma.appmenu");
topPanel.addWidget("org.kde.plasma.panelspacer");

var clock = topPanel.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);

topPanel.addWidget("org.kde.plasma.panelspacer");
topPanel.addWidget("org.kde.plasma.systemtray");

// 2. Centered Floating "The Spine" Bottom Capsule Dock (58px)
var dock = new Panel;
dock.location = "bottom";
dock.height = 58;
dock.floating = true;
dock.alignment = "center";
dock.lengthMode = "fit";
dock.hiding = "dodgewindows";

var tasks = dock.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:vortex-enter-gaming.desktop",
    "applications:vortex-launcher.desktop",
    "applications:steam.desktop",
    "applications:com.heroicgameslauncher.hgl.desktop",
    "applications:Waydroid.desktop",
    "applications:org.kde.dolphin.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:systemsettings.desktop"
]);
