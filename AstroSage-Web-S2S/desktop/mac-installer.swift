import AppKit
import CommonCrypto
import Foundation

struct PayloadPart: Codable {
    let name: String
    let sha256: String
    let size: Int64
}

struct InstallerManifest: Codable {
    let appName: String
    let version: String
    let releaseBaseUrl: String
    let repo: String
    let tag: String
    let modelBlobName: String
    let modelSha256: String
    let modelSize: Int64
    let appArchiveParts: [PayloadPart]
    let modelParts: [PayloadPart]
}

enum InstallerError: LocalizedError {
    case message(String)
    var errorDescription: String? {
        switch self {
        case .message(let text): return text
        }
    }
}

func runTool(_ launchPath: String, _ args: [String], stdinStreamFrom urls: [URL]? = nil) throws -> (Int32, String) {
    let proc = Process()
    proc.executableURL = URL(fileURLWithPath: launchPath)
    proc.arguments = args
    let outPipe = Pipe()
    proc.standardOutput = outPipe
    proc.standardError = outPipe

    var inputPipe: Pipe?
    var feedError: Error?
    var feedGroup: DispatchGroup?
    if let urls {
        let pipe = Pipe()
        proc.standardInput = pipe
        inputPipe = pipe
        let group = DispatchGroup()
        feedGroup = group
        group.enter()
        DispatchQueue.global(qos: .userInitiated).async {
            defer {
                try? pipe.fileHandleForWriting.close()
                group.leave()
            }
            let chunkSize = 4 * 1024 * 1024
            for partUrl in urls {
                do {
                    let fh = try FileHandle(forReadingFrom: partUrl)
                    defer { try? fh.close() }
                    while true {
                        let data = autoreleasepool { fh.readData(ofLength: chunkSize) }
                        if data.isEmpty { break }
                        try pipe.fileHandleForWriting.write(contentsOf: data)
                    }
                } catch {
                    feedError = error
                    return
                }
            }
        }
    }

    try proc.run()
    let capturedData = outPipe.fileHandleForReading.readDataToEndOfFile()
    feedGroup?.wait()
    proc.waitUntilExit()
    _ = inputPipe
    if let feedError {
        throw feedError
    }
    let output = String(data: capturedData, encoding: .utf8) ?? ""
    return (proc.terminationStatus, output)
}

func sha256Hex(of url: URL) throws -> String {
    let handle = try FileHandle(forReadingFrom: url)
    defer { try? handle.close() }
    var ctx = CC_SHA256_CTX()
    CC_SHA256_Init(&ctx)
    let chunkSize = 4 * 1024 * 1024
    while autoreleasepool(invoking: {
        let data = handle.readData(ofLength: chunkSize)
        if data.isEmpty { return false }
        data.withUnsafeBytes { raw in
            if let base = raw.baseAddress {
                CC_SHA256_Update(&ctx, base, CC_LONG(data.count))
            }
        }
        return true
    }) {}
    var digest = [UInt8](repeating: 0, count: Int(CC_SHA256_DIGEST_LENGTH))
    CC_SHA256_Final(&digest, &ctx)
    return digest.map { String(format: "%02x", $0) }.joined()
}

func concatenateParts(_ parts: [URL], to destination: URL) throws {
    let fm = FileManager.default
    try fm.createDirectory(at: destination.deletingLastPathComponent(), withIntermediateDirectories: true)
    let tmp = destination.appendingPathExtension("assembling")
    try? fm.removeItem(at: tmp)
    fm.createFile(atPath: tmp.path, contents: nil)
    let outHandle = try FileHandle(forWritingTo: tmp)
    defer { try? outHandle.close() }
    let chunkSize = 4 * 1024 * 1024
    for part in parts {
        let inHandle = try FileHandle(forReadingFrom: part)
        defer { try? inHandle.close() }
        while true {
            let data = autoreleasepool { inHandle.readData(ofLength: chunkSize) }
            if data.isEmpty { break }
            try outHandle.write(contentsOf: data)
        }
    }
    try outHandle.synchronize()
    try? fm.removeItem(at: destination)
    try fm.moveItem(at: tmp, to: destination)
}

func isAppleSilicon() -> Bool {
    var sysinfo = utsname()
    uname(&sysinfo)
    let machine = withUnsafePointer(to: &sysinfo.machine) {
        $0.withMemoryRebound(to: CChar.self, capacity: Int(_SYS_NAMELEN)) {
            String(cString: $0)
        }
    }
    return machine == "arm64"
}

func findGhBinary() -> String? {
    for candidate in ["/opt/homebrew/bin/gh", "/usr/local/bin/gh", "/usr/bin/gh"] {
        if FileManager.default.isExecutableFile(atPath: candidate) {
            return candidate
        }
    }
    return nil
}

final class InstallerWindowController: NSObject, NSApplicationDelegate, NSWindowDelegate {
    private var window: NSWindow!
    private var titleLabel: NSTextField!
    private var subtitleLabel: NSTextField!
    private var targetLabel: NSTextField!
    private var statusLabel: NSTextField!
    private var progressBar: NSProgressIndicator!
    private var logView: NSTextView!
    private var primaryButton: NSButton!
    private var secondaryButton: NSButton!
    private var manifest: InstallerManifest?
    private var installDestApp: URL!
    private var installing = false
    private var completed = false

    func applicationDidFinishLaunching(_ notification: Notification) {
        loadManifest()
        resolveInstallTarget()
        buildUI()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        true
    }

    private func loadManifest() {
        guard let url = Bundle.main.url(forResource: "manifest", withExtension: "json"),
              let data = try? Data(contentsOf: url),
              let decoded = try? JSONDecoder().decode(InstallerManifest.self, from: data) else {
            return
        }
        manifest = decoded
    }

    private func resolveInstallTarget() {
        let fm = FileManager.default
        if fm.isWritableFile(atPath: "/Applications") {
            installDestApp = URL(fileURLWithPath: "/Applications/AstroSage.app")
        } else {
            let userApps = fm.homeDirectoryForCurrentUser.appendingPathComponent("Applications", isDirectory: true)
            try? fm.createDirectory(at: userApps, withIntermediateDirectories: true)
            installDestApp = userApps.appendingPathComponent("AstroSage.app")
        }
    }

    private func buildUI() {
        let win = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 560, height: 390),
            styleMask: [.titled, .closable, .miniaturizable],
            backing: .buffered,
            defer: false
        )
        win.title = "Install AstroSage"
        win.center()
        win.isReleasedWhenClosed = false
        win.delegate = self
        win.appearance = NSAppearance(named: .darkAqua)
        win.backgroundColor = NSColor(calibratedRed: 0.06, green: 0.08, blue: 0.10, alpha: 1.0)
        window = win

        let content = win.contentView!

        let iconView = NSImageView(frame: NSRect(x: 24, y: 304, width: 56, height: 56))
        iconView.image = NSApp.applicationIconImage
        iconView.imageScaling = .scaleProportionallyUpOrDown
        content.addSubview(iconView)

        titleLabel = NSTextField(labelWithString: "AstroSage for Apple Silicon")
        titleLabel.frame = NSRect(x: 94, y: 334, width: 440, height: 26)
        titleLabel.font = NSFont.systemFont(ofSize: 19, weight: .semibold)
        titleLabel.textColor = .white
        content.addSubview(titleLabel)

        subtitleLabel = NSTextField(wrappingLabelWithString: "Installs AstroSage, bundled Python & MLX speech engines, neural voices, and the offline 8B astronomy brain.")
        subtitleLabel.frame = NSRect(x: 94, y: 294, width: 442, height: 36)
        subtitleLabel.font = NSFont.systemFont(ofSize: 12.5)
        subtitleLabel.textColor = NSColor(white: 0.78, alpha: 1.0)
        content.addSubview(subtitleLabel)

        targetLabel = NSTextField(labelWithString: "Destination: \(installDestApp.path)")
        targetLabel.frame = NSRect(x: 24, y: 264, width: 512, height: 18)
        targetLabel.font = NSFont.monospacedSystemFont(ofSize: 11, weight: .regular)
        targetLabel.textColor = NSColor(white: 0.65, alpha: 1.0)
        content.addSubview(targetLabel)

        progressBar = NSProgressIndicator(frame: NSRect(x: 24, y: 234, width: 512, height: 18))
        progressBar.isIndeterminate = false
        progressBar.minValue = 0
        progressBar.maxValue = 100
        progressBar.doubleValue = 0
        progressBar.style = .bar
        content.addSubview(progressBar)

        statusLabel = NSTextField(labelWithString: "Ready to install. Verified files run 100% offline once installed.")
        statusLabel.frame = NSRect(x: 24, y: 208, width: 512, height: 20)
        statusLabel.font = NSFont.systemFont(ofSize: 12, weight: .medium)
        statusLabel.textColor = NSColor(white: 0.90, alpha: 1.0)
        content.addSubview(statusLabel)

        let scroll = NSScrollView(frame: NSRect(x: 24, y: 66, width: 512, height: 132))
        scroll.hasVerticalScroller = true
        scroll.borderType = .bezelBorder
        scroll.drawsBackground = true
        scroll.backgroundColor = NSColor(calibratedRed: 0.04, green: 0.05, blue: 0.07, alpha: 1.0)

        logView = NSTextView(frame: scroll.bounds)
        logView.isEditable = false
        logView.font = NSFont.monospacedSystemFont(ofSize: 11, weight: .regular)
        logView.textColor = NSColor(white: 0.82, alpha: 1.0)
        logView.backgroundColor = NSColor(calibratedRed: 0.04, green: 0.05, blue: 0.07, alpha: 1.0)
        scroll.documentView = logView
        content.addSubview(scroll)

        secondaryButton = NSButton(title: "Quit", target: self, action: #selector(handleSecondary))
        secondaryButton.frame = NSRect(x: 332, y: 20, width: 96, height: 32)
        secondaryButton.bezelStyle = .rounded
        content.addSubview(secondaryButton)

        primaryButton = NSButton(title: "Install AstroSage", target: self, action: #selector(handlePrimary))
        primaryButton.frame = NSRect(x: 434, y: 20, width: 102, height: 32)
        primaryButton.bezelStyle = .rounded
        primaryButton.keyEquivalent = "\r"
        content.addSubview(primaryButton)
    }

    private func log(_ line: String) {
        DispatchQueue.main.async {
            let suffix = self.logView.string.isEmpty ? line : "\n\(line)"
            self.logView.string += suffix
            self.logView.scrollToEndOfDocument(nil)
        }
    }

    private func setUI(status: String, progress: Double? = nil) {
        DispatchQueue.main.async {
            self.statusLabel.stringValue = status
            if let progress {
                self.progressBar.isIndeterminate = false
                self.progressBar.doubleValue = progress
            }
        }
    }

    @objc private func handleSecondary() {
        NSApp.terminate(nil)
    }

    @objc private func handlePrimary() {
        if completed {
            NSWorkspace.shared.openApplication(at: installDestApp, configuration: NSWorkspace.OpenConfiguration()) { _, error in
                DispatchQueue.main.async {
                    if let error {
                        self.log("Launch error: \(error.localizedDescription)")
                    } else {
                        NSApp.terminate(nil)
                    }
                }
            }
            return
        }
        guard !installing else { return }
        startInstall()
    }

    private func startInstall() {
        guard let manifest else {
            log("Installer manifest.json is missing inside app bundle.")
            setUI(status: "Installer package is incomplete.")
            return
        }
        guard isAppleSilicon() else {
            log("This build targets Apple Silicon (M1/M2/M3/M4+ arm64 Macs).")
            setUI(status: "Unsupported CPU architecture (arm64 required).")
            return
        }
        installing = true
        primaryButton.isEnabled = false
        secondaryButton.isEnabled = false
        progressBar.isIndeterminate = false

        DispatchQueue.global(qos: .userInitiated).async {
            do {
                try self.runInstallPipeline(manifest: manifest)
                DispatchQueue.main.async {
                    self.installing = false
                    self.completed = true
                    self.progressBar.doubleValue = 100
                    self.statusLabel.stringValue = "AstroSage installed cleanly into \(self.installDestApp.path)."
                    self.primaryButton.title = "Launch AstroSage"
                    self.primaryButton.frame.size.width = 128
                    self.primaryButton.frame.origin.x = 408
                    self.secondaryButton.frame.origin.x = 304
                    self.secondaryButton.title = "Done"
                    self.primaryButton.isEnabled = true
                    self.secondaryButton.isEnabled = true
                }
            } catch {
                self.log("ERROR: \(error.localizedDescription)")
                DispatchQueue.main.async {
                    self.installing = false
                    self.statusLabel.stringValue = "Installation failed — see log details below."
                    self.primaryButton.title = "Retry Install"
                    self.primaryButton.isEnabled = true
                    self.secondaryButton.isEnabled = true
                }
            }
        }
    }

    private func resolveAsset(_ part: PayloadPart, cacheDir: URL, manifest: InstallerManifest, stepLabel: String) throws -> (URL, Bool) {
        let fm = FileManager.default
        let exeParent = Bundle.main.bundleURL.deletingLastPathComponent()
        var candidates: [URL] = [exeParent.appendingPathComponent(part.name)]
        if let downloads = fm.urls(for: .downloadsDirectory, in: .userDomainMask).first {
            candidates.append(downloads.appendingPathComponent(part.name))
        }
        candidates.append(fm.homeDirectoryForCurrentUser.appendingPathComponent("Desktop/\(part.name)"))

        for candidate in candidates where fm.fileExists(atPath: candidate.path) {
            setUI(status: "\(stepLabel) (verifying local \(part.name))...")
            log("Verifying local \(candidate.path)...")
            let hash = try sha256Hex(of: candidate)
            if hash == part.sha256.lowercased() {
                return (candidate, false)
            }
            log("Checksum mismatch on \(candidate.lastPathComponent); checking next source...")
        }

        try fm.createDirectory(at: cacheDir, withIntermediateDirectories: true)
        let cached = cacheDir.appendingPathComponent(part.name)
        if fm.fileExists(atPath: cached.path) {
            log("Checking cached \(part.name)...")
            if (try? sha256Hex(of: cached)) == part.sha256.lowercased() {
                log("Reusing previously downloaded \(part.name).")
                return (cached, true)
            }
            try? fm.removeItem(at: cached)
        }

        let tmp = cacheDir.appendingPathComponent(part.name + ".downloading")
        try? fm.removeItem(at: tmp)
        let urlString = "\(manifest.releaseBaseUrl.trimmingCharacters(in: CharacterSet(charactersIn: "/")))/\(part.name)"
        setUI(status: "\(stepLabel) (\(part.name))...")
        log("Downloading \(part.name)...")

        var downloaded = false
        let (curlCode, curlOut) = try runTool("/usr/bin/curl", [
            "-fL", "--retry", "3", "--retry-delay", "3", "--connect-timeout", "30",
            "--silent", "--show-error", "-o", tmp.path, urlString,
        ])
        if curlCode == 0, fm.fileExists(atPath: tmp.path) {
            downloaded = true
        } else {
            try? fm.removeItem(at: tmp)
            if let ghPath = findGhBinary() {
                log("Direct download returned exit \(curlCode); trying authenticated GitHub CLI...")
                let (ghCode, ghOut) = try runTool(ghPath, [
                    "release", "download", manifest.tag, "-R", manifest.repo, "-p", part.name, "-O", tmp.path, "--clobber",
                ])
                if ghCode == 0, fm.fileExists(atPath: tmp.path) {
                    downloaded = true
                } else {
                    log("gh download exited \(ghCode): \(ghOut.trimmingCharacters(in: .whitespacesAndNewlines))")
                    try? fm.removeItem(at: tmp)
                }
            }
            if !downloaded {
                throw InstallerError.message(
                    "Could not download \(part.name) (curl exit \(curlCode): \(curlOut.trimmingCharacters(in: .whitespacesAndNewlines))). If \(manifest.repo) is Private, download \(part.name) and its companion release parts into your Downloads folder while signed into GitHub, then click Retry Install."
                )
            }
        }

        setUI(status: "Verifying SHA-256 for \(part.name)...")
        let actual = try sha256Hex(of: tmp)
        guard actual == part.sha256.lowercased() else {
            try? fm.removeItem(at: tmp)
            throw InstallerError.message("SHA-256 verification failed for \(part.name) (expected \(part.sha256), got \(actual)).")
        }
        try? fm.removeItem(at: cached)
        try fm.moveItem(at: tmp, to: cached)
        return (cached, true)
    }

    private func findExistingVerifiedBlob(_ manifest: InstallerManifest) -> URL? {
        let fm = FileManager.default
        let home = fm.homeDirectoryForCurrentUser
        let candidates = [
            installDestApp.appendingPathComponent("Contents/Resources/runtime/models/blobs/\(manifest.modelBlobName)"),
            home.appendingPathComponent("Applications/AstroSage.app/Contents/Resources/runtime/models/blobs/\(manifest.modelBlobName)"),
            URL(fileURLWithPath: "/Applications/AstroSage.app/Contents/Resources/runtime/models/blobs/\(manifest.modelBlobName)"),
            home.appendingPathComponent(".ollama/models/blobs/\(manifest.modelBlobName)"),
        ]
        for candidate in candidates where fm.fileExists(atPath: candidate.path) {
            if let attrs = try? fm.attributesOfItem(atPath: candidate.path),
               let fileSize = attrs[.size] as? Int64,
               fileSize == manifest.modelSize,
               (try? sha256Hex(of: candidate)) == manifest.modelSha256.lowercased() {
                return candidate
            }
        }
        return nil
    }

    private func runInstallPipeline(manifest: InstallerManifest) throws {
        let fm = FileManager.default
        let cachesRoot = fm.urls(for: .cachesDirectory, in: .userDomainMask).first!
        let setupCache = cachesRoot.appendingPathComponent("AstroSageSetup", isDirectory: true)
        let stagingDir = setupCache.appendingPathComponent("Staging", isDirectory: true)

        // Check existing model reuse before checking required free space.
        let existingBlob = findExistingVerifiedBlob(manifest)
        let neededBytes: Int64 = existingBlob != nil ? 12_000_000_000 : 18_000_000_000
        let checkTarget = installDestApp.deletingLastPathComponent()
        if let vals = try? checkTarget.resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey]),
           let avail = vals.volumeAvailableCapacityForImportantUsage,
           avail < neededBytes {
            let freeGB = Double(avail) / 1_000_000_000.0
            let needGB = Int(ceil(Double(neededBytes) / 1_000_000_000.0))
            throw InstallerError.message(String(format: "Not enough free disk space (%.1f GB available, ~%d GB required for AstroSage offline installation).", freeGB, needGB))
        }

        // Quit any running instance cleanly before replacing bundle.
        for running in NSRunningApplication.runningApplications(withBundleIdentifier: "org.astrosage.planetarium") {
            running.terminate()
        }

        var localArchiveUrls: [URL] = []
        var cachedTempFiles: [URL] = []

        let exeParent = Bundle.main.bundleURL.deletingLastPathComponent()
        let totalSteps = manifest.appArchiveParts.count + (existingBlob == nil ? manifest.modelParts.count : 0) + 2
        var completedSteps = 0

        let payloadAppTar = exeParent.appendingPathComponent("_payload/astrosage-mac-arm64-app.tar.gz")
        let payloadBlob = exeParent.appendingPathComponent("_payload/models/blobs/\(manifest.modelBlobName)")

        try? fm.removeItem(at: stagingDir)
        try fm.createDirectory(at: stagingDir, withIntermediateDirectories: true)

        if fm.fileExists(atPath: payloadAppTar.path) {
            log("Installing from offline installer payload...")
            setUI(status: "Extracting AstroSage.app from offline payload...", progress: 35)
            let (code, output) = try runTool("/usr/bin/tar", ["-xzf", payloadAppTar.path, "-C", stagingDir.path])
            guard code == 0 else {
                throw InstallerError.message("Extraction failed: \(output)")
            }
        } else {
            for (idx, part) in manifest.appArchiveParts.enumerated() {
                let pct = Double(completedSteps) / Double(max(totalSteps, 1)) * 100.0
                setUI(status: "Fetching AstroSage app package part \(idx + 1) of \(manifest.appArchiveParts.count)...", progress: pct)
                let (url, fromCache) = try resolveAsset(part, cacheDir: setupCache, manifest: manifest, stepLabel: "App part \(idx + 1)/\(manifest.appArchiveParts.count)")
                localArchiveUrls.append(url)
                if fromCache { cachedTempFiles.append(url) }
                completedSteps += 1
            }

            let pctExtract = Double(completedSteps) / Double(max(totalSteps, 1)) * 100.0
            setUI(status: "Extracting AstroSage.app bundle (no extra disk copy)...", progress: pctExtract)
            log("Streaming archive parts into \(stagingDir.path)...")
            let (tarCode, tarOut) = try runTool("/usr/bin/tar", ["-xzf", "-", "-C", stagingDir.path], stdinStreamFrom: localArchiveUrls)
            guard tarCode == 0 else {
                throw InstallerError.message("Archive extraction failed (tar exit \(tarCode)): \(tarOut)")
            }
            for cached in cachedTempFiles {
                try? fm.removeItem(at: cached)
            }
            cachedTempFiles.removeAll()
        }

        let stagedApp = stagingDir.appendingPathComponent("AstroSage.app", isDirectory: true)
        guard fm.fileExists(atPath: stagedApp.appendingPathComponent("Contents/MacOS/AstroSage").path) else {
            throw InstallerError.message("AstroSage.app binary missing after extraction.")
        }

        let stagedBlob = stagedApp.appendingPathComponent("Contents/Resources/runtime/models/blobs/\(manifest.modelBlobName)")
        try fm.createDirectory(at: stagedBlob.deletingLastPathComponent(), withIntermediateDirectories: true)

        if fm.fileExists(atPath: payloadBlob.path), (try? sha256Hex(of: payloadBlob)) == manifest.modelSha256.lowercased() {
            setUI(status: "Installing offline astronomy brain from setup media...", progress: 75)
            log("Copying verified offline astronomy model...")
            try fm.copyItem(at: payloadBlob, to: stagedBlob)
        } else if let existingBlob {
            setUI(status: "Reusing verified local 8B astronomy brain...", progress: 85)
            log("Cloning verified model blob at \(existingBlob.path)...")
            try fm.copyItem(at: existingBlob, to: stagedBlob)
        } else {
            var localModelParts: [URL] = []
            for (idx, part) in manifest.modelParts.enumerated() {
                let pct = Double(completedSteps) / Double(max(totalSteps, 1)) * 100.0
                setUI(status: "Fetching 8B astronomy brain part \(idx + 1) of \(manifest.modelParts.count)...", progress: pct)
                let (url, fromCache) = try resolveAsset(part, cacheDir: setupCache, manifest: manifest, stepLabel: "Model part \(idx + 1)/\(manifest.modelParts.count)")
                localModelParts.append(url)
                if fromCache { cachedTempFiles.append(url) }
                completedSteps += 1
            }

            setUI(status: "Assembling & verifying 8B astronomy brain...", progress: 90)
            log("Assembling 4.58 GiB astronomy brain...")
            try concatenateParts(localModelParts, to: stagedBlob)
            let assembledHash = try sha256Hex(of: stagedBlob)
            guard assembledHash == manifest.modelSha256.lowercased() else {
                throw InstallerError.message("Assembled astronomy model failed SHA-256 verification.")
            }
            for cached in cachedTempFiles {
                try? fm.removeItem(at: cached)
            }
        }

        setUI(status: "Installing AstroSage.app into \(installDestApp.deletingLastPathComponent().path)...", progress: 95)
        log("Finalizing \(installDestApp.path)...")
        _ = try? runTool("/usr/bin/xattr", ["-dr", "com.apple.quarantine", stagedApp.path])

        if fm.fileExists(atPath: installDestApp.path) {
            try fm.removeItem(at: installDestApp)
        }
        try fm.moveItem(at: stagedApp, to: installDestApp)
        _ = try? runTool("/usr/bin/xattr", ["-dr", "com.apple.quarantine", installDestApp.path])

        let (verifyCode, _) = try runTool("/usr/bin/codesign", ["--verify", "--deep", "--strict", installDestApp.path])
        if verifyCode != 0 {
            log("Refreshing local ad-hoc code signature...")
            _ = try? runTool("/usr/bin/codesign", ["--force", "--deep", "--sign", "-", installDestApp.path])
        }

        try? fm.removeItem(at: stagingDir)
        if let items = try? fm.contentsOfDirectory(atPath: setupCache.path), items.isEmpty {
            try? fm.removeItem(at: setupCache)
        }

        setUI(status: "Done!", progress: 100)
        log("AstroSage \(manifest.version) is ready.")
    }
}

let app = NSApplication.shared
app.setActivationPolicy(.regular)
let delegate = InstallerWindowController()
app.delegate = delegate
app.run()
