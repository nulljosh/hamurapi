import SwiftUI

/// A colour with a light and a dark value, as red, green and blue from 0 to 1. The numbers stay readable so the tests can
/// check the contrast of both.
struct Pair {
    let light: [Double], dark: [Double]
    var color: Color {
        #if os(macOS)
        Color(nsColor: NSColor(name: nil) { look in
            let c = look.bestMatch(from: [.aqua, .darkAqua]) == .darkAqua ? dark : light
            return NSColor(srgbRed: c[0], green: c[1], blue: c[2], alpha: 1)
        })
        #else
        Color(uiColor: UIColor { traits in
            let c = traits.userInterfaceStyle == .dark ? dark : light
            return UIColor(red: c[0], green: c[1], blue: c[2], alpha: 1)
        })
        #endif
    }
}

/// The same names and values as the custom properties in web/play/index.html. Change both.
enum Theme {
    static let skyPair = Pair(light: [0.965, 0.965, 0.957], dark: [0.078, 0.090, 0.114])     // #f6f6f4, #14171d
    static let inkPair = Pair(light: [0.137, 0.149, 0.176], dark: [0.949, 0.953, 0.961])     // #23262d, #f2f3f5
    static let mutedPair = Pair(light: [0.40, 0.42, 0.46], dark: [0.655, 0.678, 0.722])      // #666b75, #a7adb8
    static let accentPair = Pair(light: [0.710, 0.314, 0.173], dark: [0.910, 0.529, 0.373])  // #b5502c, #e8875f
    static let buttonPair = Pair(light: [0.710, 0.314, 0.173], dark: [0.741, 0.337, 0.192])  // #b5502c, #bd5631: white text sits on it

    static let sky = skyPair.color
    static let ink = inkPair.color
    static let muted = mutedPair.color
    static let accent = accentPair.color
    static let button = buttonPair.color
    static let line = Color.primary.opacity(0.12)
    /// The quiet buttons and notes that sit on a glass panel.
    static let raised = Pair(light: [1, 1, 1], dark: [0.42, 0.46, 0.54]).color.opacity(0.55)
    /// Ink for words painted into the scene. They keep their white edge, so they stay dark at night too.
    static let paintInk = Color(red: 0.137, green: 0.149, blue: 0.176)
    /// Multiplied over the painted scene in dark mode.
    static let night = Color(red: 0.36, green: 0.42, blue: 0.58)
}

extension View {
    /// Liquid Glass where the OS has it, a thin material where it doesn't.
    @ViewBuilder func glass(_ radius: CGFloat = 24) -> some View {
        if #available(iOS 26, macOS 26, *) {
            self.glassEffect(.regular, in: .rect(cornerRadius: radius))
        } else {
            self.background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: radius))
                .overlay(RoundedRectangle(cornerRadius: radius).stroke(Theme.line))
        }
    }
}

struct PrimaryButton: ButtonStyle {
    @Environment(\.isEnabled) private var enabled
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.headline)
            .foregroundStyle(.white)
            .frame(maxWidth: .infinity)
            .padding(.vertical, 13)
            .background(enabled ? Theme.button : Theme.muted.opacity(0.45), in: RoundedRectangle(cornerRadius: 14))
            .opacity(configuration.isPressed ? 0.85 : 1)
    }
}

struct QuietButton: ButtonStyle {
    @Environment(\.isEnabled) private var enabled
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.subheadline.weight(.semibold))
            .foregroundStyle(Theme.ink)
            .frame(maxWidth: .infinity)
            .padding(.vertical, 11)
            .background(Theme.raised, in: RoundedRectangle(cornerRadius: 14))
            .opacity(!enabled ? 0.4 : configuration.isPressed ? 0.7 : 1)
    }
}

func fmt(_ n: Int) -> String { n.formatted(.number) }
