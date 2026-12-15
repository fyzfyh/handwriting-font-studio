// Native Mac integration check. Read fonts in memory without installing them.
import CoreGraphics
import CoreText
import Foundation

for path in CommandLine.arguments.dropFirst() {
    let url = URL(fileURLWithPath: path)
    guard let provider = CGDataProvider(url: url as CFURL), let face = CGFont(provider) else {
        fatalError("Core Graphics rejected the font")
    }
    let font = CTFontCreateWithGraphicsFont(face, 32, nil, nil)
    let chars = Array("木山川日月".utf16)
    var glyphs = [CGGlyph](repeating: 0, count: chars.count)
    precondition(CTFontGetGlyphsForCharacters(font, chars, &glyphs, chars.count))
    for glyph in glyphs {
        guard glyph != 0, let outline = CTFontCreatePathForGlyph(font, glyph, nil) else {
            fatalError("Missing glyph data")
        }
        precondition(!outline.boundingBoxOfPath.isEmpty)
    }
    print("PASS CoreText", CTFontCopyFamilyName(font), CTFontGetGlyphCount(font))
}
