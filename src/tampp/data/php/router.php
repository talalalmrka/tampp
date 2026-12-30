<?php

declare(strict_types=1);
# Talal ali abdo
/**
 * TAMPP PHP development router.
 *
 * Routes phpMyAdmin from its external installation directory, serves its
 * static assets with reliable MIME types, and provides the project directory
 * browser for all other requests.
 */
final class TamppRouter
{
    private string $root;
    private string $rootUrl;

    public function __construct()
    {
        $scheme =
            (!empty($_SERVER["HTTPS"]) && $_SERVER["HTTPS"] !== "off") ||
            (int) ($_SERVER["SERVER_PORT"] ?? 0) === 443
            ? "https"
            : "http";

        $this->rootUrl = $scheme . "://" . ($_SERVER["HTTP_HOST"] ?? "localhost");
        $root = realpath($_SERVER["DOCUMENT_ROOT"] ?? dirname(__DIR__));

        if ($root === false) {
            http_response_code(500);
            exit("Document root not found.");
        }

        $this->root = $root;
    }

    private function h(string $value): string
    {
        return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, "UTF-8");
    }

    private function url(string $path): string
    {
        $segments = explode("/", trim($path, "/"));

        return "/" . implode("/", array_map("rawurlencode", $segments));
    }

    private function size(int $bytes): string
    {
        if ($bytes < 1024) {
            return $bytes . " B";
        }

        $units = ["KB", "MB", "GB", "TB"];
        $size = $bytes / 1024;

        foreach ($units as $unit) {
            if ($size < 1024 || $unit === "TB") {
                return number_format($size, 1) . " " . $unit;
            }

            $size /= 1024;
        }

        return $bytes . " B";
    }

    private function icon(string $name, bool $isDirectory): string
    {
        if ($isDirectory) {
            return "icon-[bi--folder-fill] text-amber-500";
        }

        $extension = strtolower(pathinfo($name, PATHINFO_EXTENSION));

        $icons = [
            "php" => "icon bi-filetype-php text-indigo-500",
            "js" => "icon bi-filetype-js text-yellow-500",
            "ts" => "icon bi-filetype-tsx text-blue-500",
            "jsx" => "icon bi-filetype-jsx text-yellow-500",
            "tsx" => "icon bi-filetype-tsx text-blue-500",
            "html" => "icon bi-filetype-html text-orange-500",
            "css" => "icon bi-filetype-css text-blue-500",
            "scss" => "icon bi-filetype-scss text-pink-500",
            "json" => "icon bi-filetype-json text-yellow-600",
            "xml" => "icon bi-filetype-xml text-orange-500",
            "md" => "icon bi-filetype-md text-gray-500",
            "txt" => "icon bi-file-earmark-text text-gray-500",
            "pdf" => "icon bi-file-earmark-pdf text-red-500",
            "zip" => "icon bi-file-earmark-zip text-amber-600",
            "rar" => "icon bi-file-earmark-zip text-amber-600",
            "jpg" => "icon bi-file-earmark-image text-purple-500",
            "jpeg" => "icon bi-file-earmark-image text-purple-500",
            "png" => "icon bi-file-earmark-image text-purple-500",
            "gif" => "icon bi-file-earmark-image text-purple-500",
            "svg" => "icon bi-filetype-svg] text-orange-500",
            "webp" => "icon bi-file-earmark-image text-purple-500",
            "mp3" => "icon bi-file-earmark-music text-pink-500",
            "mp4" => "icon bi-file-earmark-play text-pink-500",
            "sql" => "icon bi-database text-blue-500",
            "sh" => "icon bi-terminal text-green-600",
            "env" => "icon-[bi--gear text-gray-500",
        ];

        return $icons[$extension] ?? "icon bi-file-earmark text-gray-400";
    }

    private function errorPage(
        int $status,
        string $title,
        string $message,
        string $rootUrl,
        string $requestedPath = "/"
    ): never {
        http_response_code($status);

        $errors = [
            403 => [
                "label" => "ACCESS DENIED",
                "icon" => "bi-shield-lock-fill",
                "color" => "amber",
            ],
            404 => [
                "label" => "PAGE NOT FOUND",
                "icon" => "bi-exclamation-triangle-fill",
                "color" => "blue",
            ],
            500 => [
                "label" => "SERVER ERROR",
                "icon" => "bi-server",
                "color" => "red",
            ],
        ];

        $error = $errors[$status] ?? $errors[500];
        $assetUrl = $rootUrl . "/dashboard/assets/style.css";
?>
        <!DOCTYPE html>
        <html lang="en">

        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">

            <title><?= $this->h("$status - $title") ?></title>

            <link rel="stylesheet" href="<?= $this->h($assetUrl) ?>">

            <meta name="color-scheme" content="light dark">
        </head>

        <body class="flex min-h-screen flex-col items-center justify-center bg-gray-50 px-4 py-12 text-gray-900 antialiased dark:bg-gray-950 dark:text-gray-100">

            <main class="w-full max-w-lg">

                <!-- Error Card -->
                <section class="overflow-hidden rounded-2xl border border-gray-200 bg-white shadow-sm dark:border-gray-800 dark:bg-gray-900 p-3">

                    <!-- Icon -->
                    <div class="px-6 pt-10 text-center sm:px-10">

                        <div class="mx-auto flex size-20 items-center justify-center rounded-2xl bg-<?= $error["color"] ?>-50 text-<?= $error["color"] ?>-600 dark:bg-<?= $error["color"] ?>-500/10 dark:text-<?= $error["color"] ?>-400">

                            <span class="icon <?= $error["icon"] ?> text-4xl"></span>

                        </div>

                        <div class="mt-7">

                            <p class="text-xs font-bold tracking-[0.2em] text-gray-400">
                                <?= $this->h($error["label"]) ?>
                            </p>

                            <h1 class="mt-3 text-7xl font-black tracking-tighter text-gray-900 dark:text-white sm:text-8xl">
                                <?= $status ?>
                            </h1>

                            <h2 class="mt-4 text-xl font-bold tracking-tight sm:text-2xl">
                                <?= $this->h($title) ?>
                            </h2>

                            <p class="mx-auto mt-3 max-w-sm text-sm leading-6 text-gray-500 dark:text-gray-400">
                                <?= $this->h($message) ?>
                            </p>

                        </div>

                    </div>

                    <!-- Requested URL -->
                    <div class="mx-6 mt-8 rounded-xl border border-gray-200 bg-gray-50 p-4 sm:mx-10 dark:border-gray-800 dark:bg-gray-950">

                        <p class="mb-2 text-xs font-semibold uppercase tracking-wider text-gray-400">
                            Requested URL
                        </p>

                        <div class="flex items-center gap-2">

                            <span class="icon bi-link-45deg shrink-0 text-lg text-gray-400"></span>

                            <code class="min-w-0 break-all text-xs text-gray-600 dark:text-gray-300">
                                <?= $this->h($requestedPath) ?>
                            </code>

                        </div>

                    </div>

                    <!-- Actions -->
                    <div class="flex flex-col gap-3 px-6 py-8 sm:flex-row sm:px-10">

                        <a
                            href="/"
                            class="flex flex-1 items-center justify-center gap-2 rounded-lg bg-blue-600 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-700 active:scale-[0.98]">
                            <span class="icon bi-house-door-fill text-base"></span>
                            Back to Home
                        </a>

                        <button
                            type="button"
                            onclick="history.length > 1 ? history.back() : location.assign('/')"
                            class="flex flex-1 items-center justify-center gap-2 rounded-lg border border-gray-200 bg-white px-5 py-3 text-sm font-semibold text-gray-700 transition hover:bg-gray-50 active:scale-[0.98] dark:border-gray-700 dark:bg-gray-900 dark:text-gray-200 dark:hover:bg-gray-800">
                            <span class="icon bi-arrow-left text-base"></span>
                            Go Back
                        </button>

                    </div>

                </section>

                <!-- Footer -->
                <footer class="mt-6 text-center">

                    <p class="text-xs text-gray-400">
                        <?= $this->h(
                            $_SERVER["SERVER_SOFTWARE"] ?? "PHP Development Server"
                        ) ?>
                        <span class="mx-1">·</span>
                        PHP <?= PHP_VERSION ?>
                    </p>

                </footer>

            </main>

        </body>

        </html>
    <?php exit();
    }

    public function run(): bool
    {
        $requestTarget = $_SERVER["REQUEST_URI"] ?? "/";
        $requestUri = parse_url($requestTarget, PHP_URL_PATH) ?: "/";
        $requestPath = $requestUri;

        /*
        |--------------------------------------------------------------------------
        | PHP Info
        |--------------------------------------------------------------------------
        */

        if (rtrim($requestUri, "/") === "/phpinfo") {
            phpinfo();
            exit();
        }

        /*
        |--------------------------------------------------------------------------
        | PHPmyadmin
        |--------------------------------------------------------------------------
        */

        // if ($requestPath === '/phpmyadmin' || $requestPath === '/phpmyadmin/') {
        //     header('Location: ' . $this->rootUrl . '/dashboard/phpmyadmin', true, 302);
        //     exit;
        // }

        /*
        |--------------------------------------------------------------------------
        | phpMyAdmin
        |--------------------------------------------------------------------------
        */

        $phpMyAdminUrl = "/phpmyadmin";

        // The router is located at CONFIG_DIR/php/router.php.
        // phpMyAdmin is installed at CONFIG_DIR/phpmyadmin/app.
        $phpMyAdminRoot = realpath(
            dirname(__DIR__) . DIRECTORY_SEPARATOR . "phpmyadmin"
        );
        // Normalize the request path.
        $isPhpMyAdminRequest =
            $requestPath === $phpMyAdminUrl ||
            str_starts_with($requestPath, $phpMyAdminUrl . "/");

        if ($isPhpMyAdminRequest) {
            // Check installation.
            if (!$phpMyAdminRoot || !is_dir($phpMyAdminRoot)) {
                $this->errorPage(
                    404,
                    "phpMyAdmin Not Installed",
                    "phpMyAdmin is not installed. Install it through the Tampp application first.",
                    $this->rootUrl,
                    $requestUri
                );
            }

            // Redirect the base URL to include a trailing slash.
            if ($requestPath === $phpMyAdminUrl) {
                header("Location: " . $phpMyAdminUrl . "/", true, 302);
                exit();
            }

            // Get the requested path inside phpMyAdmin.
            $phpMyAdminRelativePath = substr($requestPath, strlen($phpMyAdminUrl) + 1);

            $phpMyAdminRelativePath = rawurldecode($phpMyAdminRelativePath);

            // Reject invalid paths.
            if (
                str_contains($phpMyAdminRelativePath, "\0") ||
                str_contains($phpMyAdminRelativePath, "\\")
            ) {
                $this->errorPage(
                    404,
                    "Page Not Found",
                    "The requested phpMyAdmin resource could not be found.",
                    $this->rootUrl,
                    $requestUri
                );
            }

            // Resolve the requested file.
            $phpMyAdminPath = realpath(
                $phpMyAdminRoot . DIRECTORY_SEPARATOR . $phpMyAdminRelativePath
            );

            // Prevent directory traversal and symlink escapes.
            if (
                !$phpMyAdminPath ||
                ($phpMyAdminPath !== $phpMyAdminRoot &&
                    !str_starts_with(
                        $phpMyAdminPath,
                        $phpMyAdminRoot . DIRECTORY_SEPARATOR
                    ))
            ) {
                $this->errorPage(
                    404,
                    "Page Not Found",
                    "The requested phpMyAdmin resource does not exist.",
                    $this->rootUrl,
                    $requestUri
                );
            }

            // Resolve directory requests.
            if (is_dir($phpMyAdminPath)) {
                $phpMyAdminIndex = $phpMyAdminPath . DIRECTORY_SEPARATOR . "index.php";

                if (is_file($phpMyAdminIndex)) {
                    $phpMyAdminPath = realpath($phpMyAdminIndex);
                } else {
                    $this->errorPage(
                        403,
                        "Access Forbidden",
                        "Directory access is not allowed.",
                        $this->rootUrl,
                        $requestUri
                    );
                }
            }

            if (!$phpMyAdminPath || !is_file($phpMyAdminPath)) {
                $this->errorPage(
                    404,
                    "Page Not Found",
                    "The requested phpMyAdmin resource could not be found.",
                    $this->rootUrl,
                    $requestUri
                );
            }

            // Build the phpMyAdmin URL path.
            $phpMyAdminScriptName =
                $phpMyAdminUrl .
                "/" .
                str_replace(DIRECTORY_SEPARATOR, "/", $phpMyAdminRelativePath);

            if (
                is_dir($phpMyAdminRoot . DIRECTORY_SEPARATOR . $phpMyAdminRelativePath)
            ) {
                $phpMyAdminScriptName =
                    rtrim($phpMyAdminScriptName, "/") . "/index.php";
            }

            /*
            |--------------------------------------------------------------------------
            | Execute PHP Files
            |--------------------------------------------------------------------------
            */

            if (strtolower(pathinfo($phpMyAdminPath, PATHINFO_EXTENSION)) === "php") {
                $scriptName = $phpMyAdminScriptName;
                $scriptFilename = $phpMyAdminPath;

                $_SERVER["DOCUMENT_ROOT"] = $phpMyAdminRoot;
                $_SERVER["SCRIPT_FILENAME"] = $scriptFilename;
                $_SERVER["SCRIPT_NAME"] = $scriptName;
                $_SERVER["PHP_SELF"] = $scriptName;
                $_SERVER["REQUEST_URI"] = $requestUri;
                $_SERVER["QUERY_STRING"] =
                    parse_url($requestTarget, PHP_URL_QUERY) ?? "";

                $_SERVER["PATH_INFO"] = "";

                chdir($phpMyAdminRoot);

                try {
                    require $phpMyAdminPath;
                } finally {
                    chdir($this->root);
                }

                exit();
            }
            /*
            |--------------------------------------------------------------------------
            | Serve Static Files
            |--------------------------------------------------------------------------
            */

            // Prefer extension-based MIME types. File sniffing may incorrectly
            // classify minified CSS and JavaScript as text/plain on some systems.
            $extension = strtolower(pathinfo($phpMyAdminPath, PATHINFO_EXTENSION));

            $mimeTypes = [
                "css" => "text/css; charset=UTF-8",
                "js" => "application/javascript; charset=UTF-8",
                "mjs" => "application/javascript; charset=UTF-8",
                "json" => "application/json; charset=UTF-8",
                "map" => "application/json; charset=UTF-8",
                "html" => "text/html; charset=UTF-8",
                "htm" => "text/html; charset=UTF-8",
                "xml" => "application/xml; charset=UTF-8",
                "txt" => "text/plain; charset=UTF-8",
                "svg" => "image/svg+xml",
                "png" => "image/png",
                "jpg" => "image/jpeg",
                "jpeg" => "image/jpeg",
                "gif" => "image/gif",
                "webp" => "image/webp",
                "ico" => "image/x-icon",
                "avif" => "image/avif",
                "woff" => "font/woff",
                "woff2" => "font/woff2",
                "ttf" => "font/ttf",
                "otf" => "font/otf",
                "eot" => "application/vnd.ms-fontobject",
                "pdf" => "application/pdf",
                "wasm" => "application/wasm",
            ];

            $mimeType = $mimeTypes[$extension]
                ?? (mime_content_type($phpMyAdminPath) ?: "application/octet-stream");

            header("Content-Type: " . $mimeType);
            header("Content-Length: " . filesize($phpMyAdminPath));
            header("X-Content-Type-Options: nosniff");

            $modified = filemtime($phpMyAdminPath);

            if ($modified !== false) {
                header(
                    "Last-Modified: " . gmdate("D, d M Y H:i:s", $modified) . " GMT"
                );
            }

            if (($_SERVER["REQUEST_METHOD"] ?? "GET") !== "HEAD") {
                readfile($phpMyAdminPath);
            }

            exit();
        }

        /*
        |--------------------------------------------------------------------------
        | Resolve Requested Path
        |--------------------------------------------------------------------------
        */

        $decodedUri = rawurldecode($requestUri);

        $relativePath = ltrim($decodedUri, "/");

        $path = realpath($this->root . DIRECTORY_SEPARATOR . $relativePath);

        // Prevent directory traversal and symlink escapes.
        if (
            !$path ||
            ($path !== $this->root && !str_starts_with($path, $this->root . DIRECTORY_SEPARATOR))
        ) {
            $this->errorPage(
                404,
                "Page Not Found",
                "Sorry, the page or directory you are looking for does not exist or may have been moved.",
                $this->rootUrl,
                $requestUri
            );
        }

        // Serve files directly.
        if (is_file($path)) {
            return false;
        }

        // Only handle directories.
        if (!is_dir($path)) {
            $this->errorPage(
                404,
                "Page Not Found",
                "The requested resource could not be found on this server.",
                $this->rootUrl,
                $requestUri
            );
        }

        /*
        |--------------------------------------------------------------------------
        | Handle Index Files
        |--------------------------------------------------------------------------
        */

        foreach (["index.php", "index.html", "index.htm"] as $index) {
            if (is_file($path . DIRECTORY_SEPARATOR . $index)) {
                return false;
            }
        }

        /*
        |--------------------------------------------------------------------------
        | Directory Listing
        |--------------------------------------------------------------------------
        */

        $items = scandir($path);

        if ($items === false) {
            $this->errorPage(
                403,
                "Access Forbidden",
                "You do not have permission to access this directory.",
                $this->rootUrl,
                $requestUri
            );
        }

        $items = array_filter($items, static function ($item) {
            return $item !== "." && $item !== "..";
        });

        // Sort directories first, then files.
        usort($items, static function ($a, $b) use ($path) {
            $aDir = is_dir($path . DIRECTORY_SEPARATOR . $a);
            $bDir = is_dir($path . DIRECTORY_SEPARATOR . $b);

            if ($aDir !== $bDir) {
                return $bDir <=> $aDir;
            }

            return strnatcasecmp($a, $b);
        });

        // Breadcrumbs.
        $segments = array_filter(explode("/", trim($decodedUri, "/")), "strlen");

        $breadcrumbs = [];
        $currentPath = "";

        foreach ($segments as $segment) {
            $currentPath .= "/" . $segment;

            $breadcrumbs[] = [
                "name" => $segment,
                "url" => $this->url($currentPath),
            ];
        }

        $totalFiles = 0;
        $totalDirectories = 0;

        foreach ($items as $item) {
            if (is_dir($path . DIRECTORY_SEPARATOR . $item)) {
                $totalDirectories++;
            } else {
                $totalFiles++;
            }
        }

        $displayPath = "/" . trim($decodedUri, "/");

        if ($displayPath === "/") {
            $displayPath = "/";
        }

        $parentPath = dirname(rtrim($decodedUri, "/"));

        if ($parentPath === "\\" || $parentPath === ".") {
            $parentPath = "/";
        }

        $parentUrl = $this->url($parentPath);

        $assetUrl = $this->rootUrl . "/dashboard/assets/style.css";
    ?>
        <!DOCTYPE html>
        <html lang="en">

        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">

            <title>Index of <?= $this->h($displayPath) ?></title>

            <link rel="stylesheet" href="<?= $this->h($assetUrl) ?>">

            <meta name="color-scheme" content="light dark">
        </head>

        <body class="min-h-screen bg-gray-50 text-gray-900 antialiased dark:bg-gray-950 dark:text-gray-100">

            <main class="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">

                <!-- Header -->
                <header class="mb-8">

                    <div class="mb-5 flex items-center gap-3">

                        <div class="flex size-12 items-center justify-center rounded-xl bg-blue-600 text-white shadow-sm">
                            <span class="icon bi-folder2-open size-6"></span>
                        </div>

                        <div>
                            <h1 class="text-xl font-bold tracking-tight sm:text-2xl">
                                Directory Listing
                            </h1>

                            <p class="mt-1 text-sm text-gray-500 dark:text-gray-400">
                                Browse files and directories
                            </p>
                        </div>

                    </div>

                    <!-- Breadcrumbs -->
                    <nav class="flex flex-wrap items-center gap-2 rounded-xl border border-gray-200 bg-white px-4 py-3 text-sm dark:border-gray-800 dark:bg-gray-900">

                        <a href="/" class="flex items-center gap-2 text-gray-500 transition hover:text-blue-600 dark:text-gray-400">
                            <span class="icon-[bi--house-door] size-4"></span>
                            <span>Root</span>
                        </a>

                        <?php foreach ($breadcrumbs as $index => $breadcrumb): ?>

                            <span class="icon-[bi--chevron-right] size-3 text-gray-400"></span>

                            <?php if ($index === array_key_last($breadcrumbs)): ?>

                                <span class="font-semibold text-gray-900 dark:text-white">
                                    <?= $this->h($breadcrumb["name"]) ?>
                                </span>

                            <?php else: ?>

                                <a href="<?= $this->h($breadcrumb["url"]) ?>"
                                    class="text-gray-500 transition hover:text-blue-600 dark:text-gray-400">
                                    <?= $this->h($breadcrumb["name"]) ?>
                                </a>

                            <?php endif; ?>

                        <?php endforeach; ?>

                    </nav>

                </header>

                <!-- Directory Information -->
                <section class="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-3">

                    <div class="rounded-xl border border-gray-200 bg-white p-4 dark:border-gray-800 dark:bg-gray-900">
                        <div class="mb-2 flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400">
                            <span class="icon-[bi--folder] size-4"></span>
                            Directories
                        </div>

                        <p class="text-2xl font-bold tabular-nums">
                            <?= $totalDirectories ?>
                        </p>
                    </div>

                    <div class="rounded-xl border border-gray-200 bg-white p-4 dark:border-gray-800 dark:bg-gray-900">
                        <div class="mb-2 flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400">
                            <span class="icon-[bi--file-earmark] size-4"></span>
                            Files
                        </div>

                        <p class="text-2xl font-bold tabular-nums">
                            <?= $totalFiles ?>
                        </p>
                    </div>

                    <div class="col-span-2 rounded-xl border border-gray-200 bg-white p-4 dark:border-gray-800 dark:bg-gray-900 sm:col-span-1">
                        <div class="mb-2 flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400">
                            <span class="icon-[bi--folder2-open] size-4"></span>
                            Current Path
                        </div>

                        <p class="truncate text-sm font-semibold" title="<?= $this->h(
                                                                                $displayPath
                                                                            ) ?>">
                            <?= $this->h($displayPath) ?>
                        </p>
                    </div>

                </section>

                <!-- File Browser -->
                <section class="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm dark:border-gray-800 dark:bg-gray-900">

                    <!-- Toolbar -->
                    <div class="flex flex-col gap-3 border-b border-gray-200 p-4 sm:flex-row sm:items-center sm:justify-between dark:border-gray-800">

                        <div>
                            <h2 class="font-semibold">Files and Folders</h2>
                            <p class="mt-1 text-xs text-gray-500 dark:text-gray-400">
                                <?= count($items) ?> items
                            </p>
                        </div>

                        <label class="relative block w-full sm:max-w-xs">

                            <span class="icon-[bi--search] absolute left-3 top-1/2 size-4 -translate-y-1/2 text-gray-400"></span>

                            <input
                                id="directory-search"
                                type="search"
                                placeholder="Search files..."
                                autocomplete="off"
                                class="w-full rounded-lg border border-gray-200 bg-gray-50 py-2 pl-9 pr-3 text-sm outline-none transition placeholder:text-gray-400 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 dark:border-gray-700 dark:bg-gray-950">

                        </label>

                    </div>

                    <!-- Table -->
                    <div class="overflow-x-auto">

                        <table class="w-full min-w-[600px] text-left text-sm">

                            <thead class="bg-gray-50 text-xs font-semibold uppercase tracking-wider text-gray-500 dark:bg-gray-950 dark:text-gray-400">

                                <tr>
                                    <th class="px-5 py-3">Name</th>
                                    <th class="px-5 py-3">Last Modified</th>
                                    <th class="px-5 py-3 text-right">Size</th>
                                    <th class="px-5 py-3 text-right">Type</th>
                                </tr>

                            </thead>

                            <tbody id="directory-items" class="divide-y divide-gray-100 dark:divide-gray-800">

                                <?php if ($decodedUri !== "/"): ?>

                                    <tr class="directory-item transition hover:bg-gray-50 dark:hover:bg-gray-800/50" data-name="..">

                                        <td class="px-5 py-3">
                                            <a href="<?= $this->h($parentUrl) ?>"
                                                class="flex items-center gap-3 font-medium text-blue-600 hover:underline dark:text-blue-400">

                                                <span class="icon-[bi--folder-symlink] size-5 text-gray-400"></span>

                                                <span>Parent Directory</span>

                                            </a>
                                        </td>

                                        <td class="px-5 py-3 text-gray-400">—</td>
                                        <td class="px-5 py-3 text-right text-gray-400">—</td>
                                        <td class="px-5 py-3 text-right text-gray-400">Directory</td>

                                    </tr>

                                <?php endif; ?>

                                <?php foreach ($items as $item):

                                    $itemPath = $path . DIRECTORY_SEPARATOR . $item;
                                    $isDirectory = is_dir($itemPath);

                                    $itemUri = rtrim($decodedUri, "/") . "/" . $item;
                                    $itemUrl = $this->url($itemUri);

                                    $modified = filemtime($itemPath);
                                    $size = $isDirectory
                                        ? "—"
                                        : $this->size(filesize($itemPath));

                                    $extension = $isDirectory
                                        ? "Directory"
                                        : (strtoupper(
                                            pathinfo($item, PATHINFO_EXTENSION)
                                        ) ?:
                                            "File");

                                    $icon = $this->icon($item, $isDirectory);
                                ?>

                                    <tr
                                        class="directory-item transition hover:bg-gray-50 dark:hover:bg-gray-800/50"
                                        data-name="<?= $this->h(strtolower($item)) ?>">

                                        <td class="px-5 py-3">

                                            <a href="<?= $this->h($itemUrl) ?>"
                                                class="flex items-center gap-3 font-medium text-gray-800 transition hover:text-blue-600 dark:text-gray-200 dark:hover:text-blue-400">

                                                <span class="<?= $icon ?> size-5 shrink-0"></span>

                                                <span class="break-all">
                                                    <?= $this->h($item) ?>
                                                </span>

                                            </a>

                                        </td>

                                        <td class="whitespace-nowrap px-5 py-3 text-gray-500 dark:text-gray-400">
                                            <?= $modified
                                                ? date("Y-m-d H:i", $modified)
                                                : "—" ?>
                                        </td>

                                        <td class="whitespace-nowrap px-5 py-3 text-right tabular-nums text-gray-500 dark:text-gray-400">
                                            <?= $size ?>
                                        </td>

                                        <td class="whitespace-nowrap px-5 py-3 text-right text-xs text-gray-500 dark:text-gray-400">
                                            <?= $this->h($extension) ?>
                                        </td>

                                    </tr>

                                <?php
                                endforeach; ?>

                            </tbody>

                        </table>

                    </div>

                    <!-- Empty Search -->
                    <div id="empty-search" class="hidden px-5 py-12 text-center">

                        <span class="icon-[bi--search] mx-auto mb-3 block size-8 text-gray-300 dark:text-gray-600"></span>

                        <p class="font-medium">No matching files found</p>

                        <p class="mt-1 text-sm text-gray-500">
                            Try a different search term.
                        </p>

                    </div>

                    <!-- Footer -->
                    <footer class="flex flex-col gap-2 border-t border-gray-200 px-5 py-4 text-xs text-gray-500 sm:flex-row sm:items-center sm:justify-between dark:border-gray-800 dark:text-gray-400">

                        <span>
                            <?= $this->h(
                                $_SERVER["SERVER_SOFTWARE"] ?? "PHP Development Server"
                            ) ?>
                        </span>

                        <span>
                            PHP <?= PHP_VERSION ?>
                        </span>

                    </footer>

                </section>

            </main>

            <!-- Search -->
            <script>
                const searchInput = document.getElementById('directory-search');
                const directoryItems = document.querySelectorAll('.directory-item');
                const emptySearch = document.getElementById('empty-search');

                searchInput.addEventListener('input', function() {
                    const query = this.value.trim().toLowerCase();
                    let visibleCount = 0;

                    directoryItems.forEach((item) => {
                        const name = item.dataset.name || '';
                        const visible = name.includes(query);

                        item.classList.toggle('hidden', !visible);

                        if (visible) {
                            visibleCount++;
                        }
                    });

                    emptySearch.classList.toggle('hidden', visibleCount > 0);
                });
            </script>

        </body>

        </html>

<?php exit();
    }
}

return (new TamppRouter())->run();
