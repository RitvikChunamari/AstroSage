import AppKit
import CommonCrypto
import Darwin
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

final class BlockingDownloadDelegate: NSObject, URLSessionDownloadDelegate {
    private let destination: URL
    private let progressHandler: (Int64, Int64) -> Void
    private let semaphore = DispatchSemaphore(value: 0)
    private var lastReportedPct = -5
    var downloadError: Error?

    init(destination: URL, progressHandler: @escaping (Int64, Int64) -> Void) {
        self.destination = destination
        self.progressHandler = progressHandler
    }

    func urlSession(
        _ session: URLSession,
        downloadTask: URLSessionDownloadTask,
        didWriteData bytesWritten: Int64,
        totalBytesWritten: Int64,
        totalBytesExpectedToWrite: Int64
    ) {
        if totalBytesExpectedToWrite > 0 {
            let pct = Int((Double(totalBytesWritten) / Double(totalBytesExpectedToWrite)) * 100.0)
            if pct >= lastReportedPct + 2 || pct == 100 {
                lastReportedPct = pct
                progressHandler(totalBytesWritten, totalBytesExpectedToWrite)
            }
        }
    }

    func urlSession(_ session: URLSession, downloadTask: URLSessionDownloadTask, didFinishDownloadingTo location: URL) {
        if let http = downloadTask.response as? HTTPURLResponse, !(200...299).contains(http.statusCode) {
            downloadError = InstallerError.message("HTTP \(http.statusCode) downloading \(downloadTask.originalRequest?.url?.lastPathComponent ?? "file")")
            return
        }
        let fm = FileManager.default
        do {
            try? fm.removeItem(at: destination)
            try fm.moveItem(at: location, to: destination)
        } catch {
            downloadError = error
        }
    }

    func urlSession(_ session: URLSession, task: URLSessionTask, didCompleteWithError error: Error?) {
        if let error, downloadError == nil {
            downloadError = error
        }
        semaphore.signal()
    }

    func wait() {
        semaphore.wait()
    }
}

func downloadWithURLSession(urlString: String, to destination: URL, expectedSize: Int64, onProgress: @escaping (Int64, Int64) -> Void) throws {
    guard let url = URL(string: urlString) else {
        throw InstallerError.message("Invalid download URL: \(urlString)")
    }
    let config = URLSessionConfiguration.ephemeral
    config.timeoutIntervalForRequest = 60
    config.timeoutIntervalForResource = 3600
    config.httpAdditionalHeaders = ["User-Agent": "AstroSage-Installer/1.0.0"]
    let delegate = BlockingDownloadDelegate(destination: destination) { written, expected in
        onProgress(written, expected > 0 ? expected : expectedSize)
    }
    let session = URLSession(configuration: config, delegate: delegate, delegateQueue: nil)
    defer { session.finishTasksAndInvalidate() }
    let task = session.downloadTask(with: url)
    task.resume()
    delegate.wait()
    if let err = delegate.downloadError {
        throw err
    }
    guard FileManager.default.fileExists(atPath: destination.path) else {
        throw InstallerError.message("Download completed without writing \(destination.lastPathComponent).")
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
    if proc.terminationStatus == 0, let feedError {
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
    if machine == "arm64" { return true }
    // Also detect Apple Silicon when running under Rosetta translation.
    var translated: Int32 = 0
    var size = MemoryLayout<Int32>.size
    if sysctlbyname("sysctl.proc_translated", &translated, &size, nil, 0) == 0, translated == 1 {
        return true
    }
    return false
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
    private var folderButton: NSButton!
    private var primaryButton: NSButton!
    private var secondaryButton: NSButton!
    private var manifest: InstallerManifest?
    private var installDestApp: URL!
    private var customLocalFolder: URL?
    private var installing = false
    private var completed = false

    func applicationDidFinishLaunching(_ notification: Notification) {
        signal(SIGPIPE, SIG_IGN)
        loadManifest()
        resolveInstallTarget()
        buildUI()
        if !isAppleSilicon() {
            setUI(status: "Apple Silicon Mac (M1/M2/M3/M4+) required for this prebuilt app.")
            log("Detected Intel (x86_64) Mac. This standalone bundle uses Apple Silicon MLX neural engines.")
            log("To run AstroSage on an Intel Mac, clone https://github.com/RitvikChunamari/AstroSage and run ./install.sh.")
            primaryButton.isEnabled = false
        }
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
        let systemTarget = URL(fileURLWithPath: "/Applications/AstroSage.app")
        let canUseSystemApps = fm.isWritableFile(atPath: "/Applications")
            && (!fm.fileExists(atPath: systemTarget.path) || fm.isDeletableFile(atPath: systemTarget.path))
        if canUseSystemApps {
            installDestApp = systemTarget
        } else {
            let userApps = fm.homeDirectoryForCurrentUser.appendingPathComponent("Applications", isDirectory: true)
            try? fm.createDirectory(at: userApps, withIntermediateDirectories: true)
            installDestApp = userApps.appendingPathComponent("AstroSage.app")
        }
    }

    private func buildUI() {
        let win = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 580, height: 400),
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

        let iconView = NSImageView(frame: NSRect(x: 24, y: 314, width: 56, height: 56))
        iconView.image = NSApp.applicationIconImage
        iconView.imageScaling = .scaleProportionallyUpOrDown
        content.addSubview(iconView)

        titleLabel = NSTextField(labelWithString: "AstroSage for Apple Silicon")
        titleLabel.frame = NSRect(x: 94, y: 344, width: 460, height: 26)
        titleLabel.font = NSFont.systemFont(ofSize: 19, weight: .semibold)
        titleLabel.textColor = .white
        content.addSubview(titleLabel)

        subtitleLabel = NSTextField(wrappingLabelWithString: "Installs AstroSage, bundled Python & MLX speech engines, neural voices, and the offline 8B astronomy brain.")
        subtitleLabel.frame = NSRect(x: 94, y: 304, width: 462, height: 36)
        subtitleLabel.font = NSFont.systemFont(ofSize: 12.5)
        subtitleLabel.textColor = NSColor(white: 0.78, alpha: 1.0)
        content.addSubview(subtitleLabel)

        targetLabel = NSTextField(labelWithString: "Destination: \(installDestApp.path)")
        targetLabel.frame = NSRect(x: 24, y: 274, width: 532, height: 18)
        targetLabel.font = NSFont.monospacedSystemFont(ofSize: 11, weight: .regular)
        targetLabel.textColor = NSColor(white: 0.65, alpha: 1.0)
        content.addSubview(targetLabel)

        progressBar = NSProgressIndicator(frame: NSRect(x: 24, y: 244, width: 532, height: 18))
        progressBar.isIndeterminate = false
        progressBar.minValue = 0
        progressBar.maxValue = 100
        progressBar.doubleValue = 0
        progressBar.style = .bar
        content.addSubview(progressBar)

        statusLabel = NSTextField(labelWithString: "Ready to install. Verified files run 100% offline once installed.")
        statusLabel.frame = NSRect(x: 24, y: 218, width: 532, height: 20)
        statusLabel.font = NSFont.systemFont(ofSize: 12, weight: .medium)
        statusLabel.textColor = NSColor(white: 0.90, alpha: 1.0)
        content.addSubview(statusLabel)

        let scroll = NSScrollView(frame: NSRect(x: 24, y: 66, width: 532, height: 142))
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

        folderButton = NSButton(title: "Local Folder…", target: self, action: #selector(handleChooseFolder))
        folderButton.frame = NSRect(x: 24, y: 20, width: 126, height: 32)
        folderButton.bezelStyle = .rounded
        content.addSubview(folderButton)

        secondaryButton = NSButton(title: "Quit", target: self, action: #selector(handleSecondary))
        secondaryButton.frame = NSRect(x: 332, y: 20, width: 96, height: 32)
        secondaryButton.bezelStyle = .rounded
        content.addSubview(secondaryButton)

        primaryButton = NSButton(title: "Install AstroSage", target: self, action: #selector(handlePrimary))
        primaryButton.frame = NSRect(x: 434, y: 20, width: 122, height: 32)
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
                self.progressBar.doubleValue = min(100.0, max(0.0, progress))
            }
        }
    }

    @objc private func handleChooseFolder() {
        guard !installing else { return }
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.allowsMultipleSelection = false
        panel.message = "Optional: select a folder if you already downloaded the release .part files."
        if panel.runModal() == .OK, let url = panel.url {
            customLocalFolder = url
            log("Local payload search folder set to: \(url.path)")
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
        folderButton.isEnabled = false
        progressBar.isIndeterminate = false

        DispatchQueue.global(qos: .userInitiated).async {
            do {
                try self.runInstallPipeline(manifest: manifest)
                DispatchQueue.main.async {
                    self.installing = false
                    self.completed = true
                    self.progressBar.doubleValue = 100
                    self.targetLabel.stringValue = "Destination: \(self.installDestApp.path)"
                    self.statusLabel.stringValue = "AstroSage installed cleanly into \(self.installDestApp.path)."
                    self.primaryButton.title = "Launch AstroSage"
                    self.primaryButton.frame.size.width = 136
                    self.primaryButton.frame.origin.x = 420
                    self.secondaryButton.frame.origin.x = 316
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
                    self.folderButton.isEnabled = true
                }
            }
        }
    }

    private func findLocalCandidate(_ part: PayloadPart) -> URL? {
        let fm = FileManager.default
        var dirs: [URL] = []
        if let customLocalFolder { dirs.append(customLocalFolder) }
        dirs.append(Bundle.main.bundleURL.deletingLastPathComponent())
        if let downloads = fm.urls(for: .downloadsDirectory, in: .userDomainMask).first {
            dirs.append(downloads)
        }
        dirs.append(fm.homeDirectoryForCurrentUser.appendingPathComponent("Desktop", isDirectory: true))

        let expectedHash = part.sha256.lowercased()
        for dir in dirs {
            let exact = dir.appendingPathComponent(part.name)
            if fm.fileExists(atPath: exact.path) {
                if let attrs = try? fm.attributesOfItem(atPath: exact.path),
                   let sz = attrs[.size] as? Int64,
                   sz == part.size,
                   (try? sha256Hex(of: exact)) == expectedHash {
                    return exact
                }
            }
            if let items = try? fm.contentsOfDirectory(at: dir, includingPropertiesForKeys: [.fileSizeKey], options: [.skipsHiddenFiles]) {
                for item in items where item.lastPathComponent != part.name && item.lastPathComponent.contains(part.name.prefix(16)) {
                    if let vals = try? item.resourceValues(forKeys: [.fileSizeKey]),
                       let sz = vals.fileSize,
                       Int64(sz) == part.size,
                       (try? sha256Hex(of: item)) == expectedHash {
                        return item
                    }
                }
            }
        }
        return nil
    }

    private func resolveAsset(
        _ part: PayloadPart,
        cacheDir: URL,
        manifest: InstallerManifest,
        stepLabel: String,
        progressStart: Double,
        progressSpan: Double
    ) throws -> (URL, Bool) {
        let fm = FileManager.default
        let expectedHash = part.sha256.lowercased()

        setUI(status: "\(stepLabel) (checking local files)...", progress: progressStart)
        if let localMatch = findLocalCandidate(part) {
            log("Using verified local \(localMatch.lastPathComponent).")
            return (localMatch, false)
        }

        try fm.createDirectory(at: cacheDir, withIntermediateDirectories: true)
        let cached = cacheDir.appendingPathComponent(part.name)
        if fm.fileExists(atPath: cached.path) {
            log("Checking cached \(part.name)...")
            if let attrs = try? fm.attributesOfItem(atPath: cached.path),
               let sz = attrs[.size] as? Int64,
               sz == part.size,
               (try? sha256Hex(of: cached)) == expectedHash {
                log("Reusing previously downloaded \(part.name).")
                return (cached, true)
            }
            try? fm.removeItem(at: cached)
        }

        let tmp = cacheDir.appendingPathComponent(part.name + ".downloading")
        let urlString = "\(manifest.releaseBaseUrl.trimmingCharacters(in: CharacterSet(charactersIn: "/")))/\(part.name)"
        var downloaded = false
        var lastErr = ""

        for attempt in 1...3 where !downloaded {
            try? fm.removeItem(at: tmp)
            setUI(status: "\(stepLabel) (connecting, attempt \(attempt)/3)...", progress: progressStart)
            log("Downloading \(part.name) (attempt \(attempt)/3)...")
            do {
                try downloadWithURLSession(urlString: urlString, to: tmp, expectedSize: part.size) { written, expected in
                    let frac = expected > 0 ? min(1.0, Double(written) / Double(expected)) : 0
                    let pct = Int(frac * 100.0)
                    let mbW = Int(written / 1_048_576)
                    let mbT = Int(max(expected, part.size) / 1_048_576)
                    self.setUI(
                        status: "\(stepLabel) — \(pct)% (\(mbW) / \(mbT) MB)",
                        progress: progressStart + (progressSpan * frac * 0.92)
                    )
                }
                downloaded = true
            } catch {
                lastErr = error.localizedDescription
                log("URLSession download error: \(lastErr)")
                if attempt < 3 {
                    Thread.sleep(forTimeInterval: TimeInterval(2 * attempt))
                }
            }
        }

        if !downloaded {
            try? fm.removeItem(at: tmp)
            log("Falling back to /usr/bin/curl for \(part.name)...")
            let (curlCode, curlOut) = try runTool("/usr/bin/curl", [
                "-fL", "--retry", "3", "--retry-delay", "3", "--connect-timeout", "30",
                "--silent", "--show-error", "-o", tmp.path, urlString,
            ])
            if curlCode == 0, fm.fileExists(atPath: tmp.path) {
                downloaded = true
            } else {
                lastErr = "curl exit \(curlCode): \(curlOut.trimmingCharacters(in: .whitespacesAndNewlines))"
                try? fm.removeItem(at: tmp)
            }
        }

        if !downloaded, let ghPath = findGhBinary() {
            log("Trying authenticated GitHub CLI for \(part.name)...")
            let (ghCode, ghOut) = try runTool(ghPath, [
                "release", "download", manifest.tag, "-R", manifest.repo, "-p", part.name, "-O", tmp.path, "--clobber",
            ])
            if ghCode == 0, fm.fileExists(atPath: tmp.path) {
                downloaded = true
            } else {
                lastErr = "gh exit \(ghCode): \(ghOut.trimmingCharacters(in: .whitespacesAndNewlines))"
                try? fm.removeItem(at: tmp)
            }
        }

        if !downloaded {
            throw InstallerError.message(
                "Could not download \(part.name) (\(lastErr)). Check your internet connection, or click 'Local Folder…' if you already downloaded the release files."
            )
        }

        setUI(status: "Verifying SHA-256 for \(part.name)...", progress: progressStart + progressSpan * 0.95)
        let actual = try sha256Hex(of: tmp)
        guard actual == expectedHash else {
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

        let existingBlob = findExistingVerifiedBlob(manifest)
        let neededBytes: Int64 = existingBlob != nil ? 8_000_000_000 : 12_000_000_000
        let checkTarget = installDestApp.deletingLastPathComponent()
        if let vals = try? checkTarget.resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey]),
           let avail = vals.volumeAvailableCapacityForImportantUsage,
           avail < neededBytes {
            let freeGB = Double(avail) / 1_000_000_000.0
            let needGB = Int(ceil(Double(neededBytes) / 1_000_000_000.0))
            throw InstallerError.message(String(format: "Not enough free disk space (%.1f GB available, ~%d GB required for AstroSage offline installation).", freeGB, needGB))
        }

        for running in NSRunningApplication.runningApplications(withBundleIdentifier: "org.astrosage.planetarium") {
            running.terminate()
        }

        var localArchiveUrls: [URL] = []
        var cachedTempFiles: [URL] = []

        let exeParent = Bundle.main.bundleURL.deletingLastPathComponent()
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
            let appWeight = existingBlob != nil ? 75.0 : 42.0
            let perPart = appWeight / Double(max(manifest.appArchiveParts.count, 1))
            for (idx, part) in manifest.appArchiveParts.enumerated() {
                let startPct = Double(idx) * perPart
                let (url, fromCache) = try resolveAsset(
                    part,
                    cacheDir: setupCache,
                    manifest: manifest,
                    stepLabel: "App package \(idx + 1)/\(manifest.appArchiveParts.count)",
                    progressStart: startPct,
                    progressSpan: perPart
                )
                localArchiveUrls.append(url)
                if fromCache { cachedTempFiles.append(url) }
            }

            setUI(status: "Extracting AstroSage.app bundle...", progress: appWeight + 4.0)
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
            setUI(status: "Installing offline astronomy brain from setup media...", progress: 82)
            log("Copying verified offline astronomy model...")
            try fm.copyItem(at: payloadBlob, to: stagedBlob)
        } else if let existingBlob {
            setUI(status: "Reusing verified local 8B astronomy brain...", progress: 85)
            log("Cloning verified model blob at \(existingBlob.path)...")
            try fm.copyItem(at: existingBlob, to: stagedBlob)
        } else {
            var localModelParts: [URL] = []
            let modelStart = 50.0
            let modelSpan = 36.0 / Double(max(manifest.modelParts.count, 1))
            for (idx, part) in manifest.modelParts.enumerated() {
                let (url, fromCache) = try resolveAsset(
                    part,
                    cacheDir: setupCache,
                    manifest: manifest,
                    stepLabel: "Astronomy brain \(idx + 1)/\(manifest.modelParts.count)",
                    progressStart: modelStart + Double(idx) * modelSpan,
                    progressSpan: modelSpan
                )
                localModelParts.append(url)
                if fromCache { cachedTempFiles.append(url) }
            }

            setUI(status: "Assembling & verifying 8B astronomy brain...", progress: 88)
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

        setUI(status: "Installing AstroSage.app into \(installDestApp.deletingLastPathComponent().path)...", progress: 93)
        log("Finalizing \(installDestApp.path)...")
        _ = try? runTool("/usr/bin/xattr", ["-dr", "com.apple.quarantine", stagedApp.path])

        do {
            if fm.fileExists(atPath: installDestApp.path) {
                try fm.removeItem(at: installDestApp)
            }
            let (dittoCode, dittoOut) = try runTool("/usr/bin/ditto", [stagedApp.path, installDestApp.path])
            if dittoCode != 0 {
                throw InstallerError.message("ditto failed (\(dittoCode)): \(dittoOut)")
            }
        } catch {
            // Fall back to ~/Applications if /Applications rejected replacement.
            let userApps = fm.homeDirectoryForCurrentUser.appendingPathComponent("Applications", isDirectory: true)
            let fallbackApp = userApps.appendingPathComponent("AstroSage.app")
            if installDestApp.path != fallbackApp.path {
                log("Cannot write \(installDestApp.path) (\(error.localizedDescription)); installing to \(fallbackApp.path)...")
                try fm.createDirectory(at: userApps, withIntermediateDirectories: true)
                installDestApp = fallbackApp
                if fm.fileExists(atPath: installDestApp.path) {
                    try fm.removeItem(at: installDestApp)
                }
                let (dittoCode, dittoOut) = try runTool("/usr/bin/ditto", [stagedApp.path, installDestApp.path])
                guard dittoCode == 0 else {
                    throw InstallerError.message("Could not copy AstroSage.app to \(installDestApp.path): \(dittoOut)")
                }
            } else {
                throw error
            }
        }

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
