// emoji.js — нарисовать составной значок средствами macOS: osascript -l JavaScript emoji.js "🤦‍♂️" файл.png. Вызывает tools/build.py
ObjC.import("AppKit");
function run(a) {
    var n = 640, s = $.NSString.alloc.initWithUTF8String(a[0]), f = $.NSFont.fontWithNameSize("Apple Color Emoji", 440), d = $.NSMutableDictionary.alloc.init; d.setObjectForKey(f, $.NSFontAttributeName);
    var rep = $.NSBitmapImageRep.alloc.initWithBitmapDataPlanesPixelsWidePixelsHighBitsPerSampleSamplesPerPixelHasAlphaIsPlanarColorSpaceNameBytesPerRowBitsPerPixel(null, n, n, 8, 4, true, false, $.NSCalibratedRGBColorSpace, 0, 0);
    $.NSGraphicsContext.saveGraphicsState; $.NSGraphicsContext.setCurrentContext($.NSGraphicsContext.graphicsContextWithBitmapImageRep(rep));
    s.drawAtPointWithAttributes($.NSMakePoint(40, 60), d); $.NSGraphicsContext.currentContext.flushGraphics; $.NSGraphicsContext.restoreGraphicsState;
    rep.representationUsingTypeProperties(4, $.NSDictionary.dictionary).writeToFileAtomically(a[1], true); return "ok";
}
