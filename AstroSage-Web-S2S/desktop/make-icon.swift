import AppKit
let size = 1024.0
let image = NSImage(size:NSSize(width:size,height:size))
image.lockFocus()
NSColor(calibratedRed:0.063,green:0.078,blue:0.09,alpha:1).setFill()
NSBezierPath(roundedRect:NSRect(x:48,y:48,width:928,height:928),xRadius:210,yRadius:210).fill()
let amber = NSColor(calibratedRed:0.90,green:0.72,blue:0.48,alpha:1)
amber.setStroke()
let ring = NSBezierPath(ovalIn:NSRect(x:224,y:224,width:576,height:576));ring.lineWidth=20;ring.stroke()
let tilted=NSBezierPath(ovalIn:NSRect(x:120,y:365,width:784,height:294))
var transform=AffineTransform();transform.translate(x:512,y:512);transform.rotate(byDegrees:32);transform.translate(x:-512,y:-512)
tilted.transform(using:transform);tilted.lineWidth=16;tilted.stroke()
amber.setFill();NSBezierPath(ovalIn:NSRect(x:451,y:451,width:122,height:122)).fill()
NSColor(calibratedRed:0.94,green:0.93,blue:0.90,alpha:1).setFill();NSBezierPath(ovalIn:NSRect(x:709,y:693,width:70,height:70)).fill()
image.unlockFocus()
let data=NSBitmapImageRep(data:image.tiffRepresentation!)!.representation(using:.png,properties:[:])!
try data.write(to:URL(fileURLWithPath:CommandLine.arguments[1]))
