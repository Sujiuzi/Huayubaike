/**
 * Flower Encyclopedia — Client-side JavaScript
 * Handles: search, upload preview, gallery lightbox, social features
 */

document.addEventListener("DOMContentLoaded", () => {
    initSearch();
    initUpload();
    initGallery();
    initQuickChips();
    initRegisterForm();
});

/* ===========================================
   Search Module
   =========================================== */

function initSearch() {
    const input = document.querySelector("[data-search-input]");
    const btn = document.querySelector("[data-search-btn]");
    const resultsArea = document.querySelector("[data-search-results]");
    const featuredSection = document.querySelector("[data-featured]");

    if (!input) return;

    let debounceTimer;

    function doSearch(q) {
        if (!resultsArea) return;

        const wrapper = input.closest(".search-wrapper");
        wrapper.classList.add("search-loading");

        fetch(`/api/flowers/search?q=${encodeURIComponent(q)}`)
            .then((r) => r.json())
            .then((data) => {
                wrapper.classList.remove("search-loading");

                var hasFlowers = data.results && data.results.length > 0;
                var hasUploads = data.uploads && data.uploads.length > 0;

                if (!hasFlowers && !hasUploads) {
                    resultsArea.innerHTML =
                        '<div class="no-results"><div class="no-results-icon"></div><p>' +
                        (data.message || "未找到相关花卉") + '</p></div>';
                    if (featuredSection) featuredSection.style.display = "";
                    return;
                }

                if (featuredSection) featuredSection.style.display = "none";

                var html = "";
                if (hasFlowers) {
                    html += '<h2 class="section-title">花卉百科</h2>' +
                        '<div class="flower-grid">' + renderFlowerCards(data.results) + '</div>';
                }
                if (hasUploads) {
                    html += '<h2 class="section-title">花友作品</h2>' +
                        '<div class="gallery-grid">' +
                        data.uploads.map(function(u) { return renderUploadCard(u); }).join("") +
                        '</div>';
                }
                resultsArea.innerHTML = html;
                bindLightboxCards();
            })
            .catch(function() {
                wrapper.classList.remove("search-loading");
            });
    }

    input.addEventListener("input", function() {
        clearTimeout(debounceTimer);
        var q = input.value.trim();
        if (q.length >= 1) {
            debounceTimer = setTimeout(function() { doSearch(q); }, 350);
        } else {
            if (resultsArea) resultsArea.innerHTML = "";
            if (featuredSection) featuredSection.style.display = "";
        }
    });

    input.addEventListener("keydown", function(e) {
        if (e.key === "Enter") {
            clearTimeout(debounceTimer);
            var q = input.value.trim();
            if (q) doSearch(q);
        }
    });

    if (btn) {
        btn.addEventListener("click", function() {
            clearTimeout(debounceTimer);
            var q = input.value.trim();
            if (q) doSearch(q);
        });
    }
}

function renderFlowerCards(flowers) {
    return flowers.map(function(f) {
        return '<a href="/flower/' + f.id + '" class="flower-card">' +
            (f.image_url
                ? '<img class="flower-card-img" src="' + escHtml(f.image_url) + '" alt="' + escHtml(f.name) + '" loading="lazy" onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\'">'
                : "") +
            '<div class="flower-card-img-placeholder" style="' + (f.image_url ? "display:none" : "") + '"></div>' +
            '<div class="flower-card-body">' +
            '<div class="flower-card-name">' + escHtml(f.name) + '</div>' +
            '<div class="flower-card-sci">' + escHtml(f.name_en || f.scientific_name || "") + '</div>' +
            '</div></a>';
    }).join("");
}

function renderUploadCard(u) {
    var mediaPath = u.file_type === "image"
        ? "/uploads/images/" + u.filename
        : "/uploads/videos/" + u.filename;
    var thumbPath = u.file_type === "image"
        ? "/uploads/thumbnails/" + u.filename
        : "";

    return '<div class="gallery-card" data-lightbox=\'' + escAttr(JSON.stringify(u)) + '\'>' +
        (u.file_type === "image"
            ? '<img class="gallery-card-media" src="' + (thumbPath || mediaPath) + '" alt="' + escHtml(u.flower_name) + '" loading="lazy">'
            : '<div class="gallery-card-media" style="background:#1c1917;display:flex;align-items:center;justify-content:center;"><video src="' + mediaPath + '" style="width:100%;height:100%;object-fit:cover;" preload="metadata"></video><div class="play-icon">▶</div></div>'
        ) +
        '<div class="gallery-card-body">' +
        '<div class="gallery-card-name">' + escHtml(u.flower_name) + '</div>' +
        '<div class="gallery-card-meta">' +
        (u.location ? '<span>📍 ' + escHtml(u.location) + '</span>' : "") +
        (u.captured_at ? '<span>📅 ' + escHtml(u.captured_at) + '</span>' : "") +
        '</div>' +
        (u.notes ? '<div class="gallery-card-notes">' + escHtml(u.notes) + '</div>' : "") +
        '<div class="stats-bar">' +
        '<span class="stat-item' + (u.is_liked ? ' liked' : '') + '">❤️ ' + (u.likes_count || 0) + '</span>' +
        '<span class="stat-item">👁 ' + (u.views_count || 0) + '</span>' +
        '<span class="stat-item">💬 ' + (u.comment_count || 0) + '</span>' +
        '</div></div></div>';
}

function initQuickChips() {
    var chips = document.querySelectorAll("[data-chip]");
    var input = document.querySelector("[data-search-input]");

    chips.forEach(function(chip) {
        chip.addEventListener("click", function() {
            if (input) {
                input.value = chip.dataset.chip;
                input.dispatchEvent(new Event("input"));
                input.focus();
            }
        });
    });
}

/* ===========================================
   Upload Module
   =========================================== */

function initUpload() {
    var dropZone = document.querySelector("[data-drop-zone]");
    var fileInput = document.querySelector("[data-file-input]");
    var previewArea = document.querySelector("[data-preview]");
    var form = document.querySelector("[data-upload-form]");

    if (!dropZone || !fileInput) return;

    dropZone.addEventListener("click", function() { fileInput.click(); });

    dropZone.addEventListener("dragover", function(e) {
        e.preventDefault();
        dropZone.classList.add("drag-over");
    });

    dropZone.addEventListener("dragleave", function() {
        dropZone.classList.remove("drag-over");
    });

    dropZone.addEventListener("drop", function(e) {
        e.preventDefault();
        dropZone.classList.remove("drag-over");
        handleFiles(e.dataTransfer.files);
    });

    fileInput.addEventListener("change", function() {
        handleFiles(fileInput.files);
    });

    function handleFiles(files) {
        if (!files.length) return;
        var file = files[0];
        if (previewArea) {
            var url = URL.createObjectURL(file);
            if (file.type.startsWith("image/")) {
                previewArea.innerHTML = '<img src="' + url + '" alt="Preview">';
            } else if (file.type.startsWith("video/")) {
                previewArea.innerHTML = '<video src="' + url + '" controls></video>';
            }
        }
    }

    if (form) {
        form.addEventListener("submit", async function(e) {
            e.preventDefault();

            var data = new FormData(form);
            var flowerName = (data.get("flower_name") || "").trim();
            var file = data.get("file");

            if (!flowerName) { showToast("请输入花名", "error"); return; }
            if (!file || !file.name) { showToast("请选择文件", "error"); return; }

            var btn = form.querySelector("button[type='submit']");
            var originalText = btn.textContent;
            btn.textContent = "上传中...";
            btn.disabled = true;

            try {
                var resp = await fetch("/api/uploads", { method: "POST", body: data });
                var result = await resp.json();

                if (resp.ok) {
                    showToast("上传成功！", "success");
                    form.reset();
                    if (previewArea) previewArea.innerHTML = "";
                    setTimeout(function() { window.location.href = "/gallery"; }, 1200);
                } else {
                    showToast(result.error || "上传失败", "error");
                }
            } catch(e) {
                showToast("网络错误，请重试", "error");
            } finally {
                btn.textContent = originalText;
                btn.disabled = false;
            }
        });
    }
}

/* ===========================================
   Gallery / Lightbox Module
   =========================================== */

function initGallery() {
    var grid = document.querySelector("[data-gallery-grid]");
    var loadMoreBtn = document.querySelector("[data-load-more]");
    var filterBtns = document.querySelectorAll("[data-filter]");

    if (!grid) return;

    var currentPage = 1;
    var currentFilter = "";

    async function loadUploads(page, filter, append) {
        var params = new URLSearchParams();
        params.set("page", page);
        params.set("per_page", "20");
        if (filter) params.set("type", filter);

        try {
            var resp = await fetch("/api/uploads?" + params);
            var data = await resp.json();
            var html = data.results.map(renderUploadCard).join("");

            if (append) {
                grid.insertAdjacentHTML("beforeend", html);
            } else {
                grid.innerHTML = html || '<div class="empty-state"><div class="empty-state-icon"></div><p>还没有人上传照片</p></div>';
            }

            if (loadMoreBtn) {
                loadMoreBtn.style.display = data.has_more ? "block" : "none";
                loadMoreBtn.disabled = false;
                loadMoreBtn.textContent = "加载更多";
            }

            bindLightboxCards();
            loadCommentCounts(data.results);
        } catch(e) {
            if (!append) {
                grid.innerHTML = '<div class="empty-state"><p>加载失败，请刷新页面</p></div>';
            }
        }
    }

    async function loadCommentCounts(uploads) {
        for (var i = 0; i < uploads.length; i++) {
            var u = uploads[i];
            try {
                var resp = await fetch("/api/uploads/" + u.id + "/comments");
                var data = await resp.json();
                var countEl = document.querySelector('.comment-count[data-upload="' + u.id + '"]');
                if (countEl) countEl.textContent = data.comments.length;
            } catch(e) {}
        }
    }

    function bindLightboxCards() {
        document.querySelectorAll("[data-lightbox]").forEach(function(card) {
            card.removeEventListener("click", handleLightboxClick);
            card.addEventListener("click", handleLightboxClick);
        });
    }

    function handleLightboxClick() {
        var data = JSON.parse(this.dataset.lightbox);
        openLightbox(data);
    }

    if (loadMoreBtn) {
        loadMoreBtn.addEventListener("click", async function() {
            currentPage++;
            loadMoreBtn.disabled = true;
            loadMoreBtn.textContent = "加载中...";
            await loadUploads(currentPage, currentFilter, true);
        });
    }

    filterBtns.forEach(function(btn) {
        btn.addEventListener("click", function() {
            filterBtns.forEach(function(b) { b.classList.remove("active"); });
            btn.classList.add("active");
            currentFilter = btn.dataset.filter;
            currentPage = 1;
            loadUploads(1, currentFilter);
        });
    });

    loadUploads(1, "");
}

/* ===========================================
   Lightbox — with social features
   =========================================== */

function openLightbox(data) {
    var existing = document.querySelector(".lightbox-overlay");
    if (existing) existing.remove();

    var mediaPath = data.file_type === "image"
        ? "/uploads/images/" + data.filename
        : "/uploads/videos/" + data.filename;

    var overlay = document.createElement("div");
    overlay.className = "lightbox-overlay";
    overlay.id = "lightbox-" + data.id;
    overlay.innerHTML =
        '<button class="lightbox-close" id="lb-close-' + data.id + '">✕</button>' +
        '<div class="lightbox-content">' +
        (data.file_type === "image"
            ? '<img src="' + escHtml(mediaPath) + '" alt="' + escHtml(data.flower_name) + '">'
            : '<video src="' + escHtml(mediaPath) + '" controls autoplay></video>'
        ) +
        '<div class="lightbox-info">' +
        '<h3>' + escHtml(data.flower_name) + '</h3>' +
        '<div class="meta">' +
        (data.location ? '📍 ' + escHtml(data.location) : "") +
        (data.captured_at ? ' · 📅 ' + escHtml(data.captured_at) : "") +
        '</div>' +
        (data.notes ? '<p>' + escHtml(data.notes) + '</p>' : "") +
        '<div style="display:flex;align-items:center;gap:1rem;margin-top:0.75rem;">' +
        '<button class="like-btn' + (data.is_liked ? ' liked' : '') + '" id="lb-like-' + data.id + '">' +
        '<svg viewBox="0 0 24 24" fill="' + (data.is_liked ? 'currentColor' : 'none') + '" stroke="currentColor" stroke-width="2"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>' +
        '<span id="lb-likes-count-' + data.id + '">' + (data.likes_count || 0) + '</span>' +
        '</button>' +
        '<span class="view-count">👁 ' + (data.views_count || 0) + '</span>' +
        '</div>' +
        '<div class="comments-section">' +
        '<div class="comments-title">评论</div>' +
        '<div class="comment-list" id="lb-comments-' + data.id + '"></div>' +
        '<div id="lb-comment-form-' + data.id + '"></div>' +
        '</div>' +
        '</div></div>';

    // Close handlers
    overlay.addEventListener("click", function(e) {
        if (e.target === overlay) overlay.remove();
    });
    document.addEventListener("keydown", function closeOnEsc(e) {
        if (e.key === "Escape") {
            overlay.remove();
            document.removeEventListener("keydown", closeOnEsc);
        }
    });

    document.body.appendChild(overlay);

    // Track view
    trackView(data.id);
    // Load comments
    loadComments(data.id);
    // Render comment form
    renderCommentForm(data.id);
    // Bind like button
    bindLikeButton(data.id);
}

/* ===========================================
   Social: Like
   =========================================== */

function bindLikeButton(uploadId) {
    var btn = document.getElementById("lb-like-" + uploadId);
    if (!btn) return;

    btn.addEventListener("click", async function() {
        try {
            var resp = await fetch("/api/uploads/" + uploadId + "/like", { method: "POST" });
            if (!resp.ok) {
                if (resp.status === 401) {
                    showToast("请先登录后再点赞", "error");
                }
                return;
            }
            var result = await resp.json();
            document.getElementById("lb-likes-count-" + uploadId).textContent = result.likes_count;

            if (result.is_liked) {
                btn.classList.add("liked");
                btn.querySelector("svg").setAttribute("fill", "currentColor");
            } else {
                btn.classList.remove("liked");
                btn.querySelector("svg").setAttribute("fill", "none");
            }

            // Update card stats too
            var statEls = document.querySelectorAll('.stat-item.liked, .stat-item');
            statEls.forEach(function(el) {
                if (el.textContent.indexOf('❤️') === 0) {
                    var parts = el.textContent.split(' ');
                    // Best-effort update — reload would be more reliable
                }
            });
        } catch(e) {
            showToast("网络错误", "error");
        }
    });
}

/* ===========================================
   Social: View tracking
   =========================================== */

async function trackView(uploadId) {
    try {
        var resp = await fetch("/api/uploads/" + uploadId + "/view", { method: "POST" });
        var data = await resp.json();
        // Update the lightbox view count
        var el = document.querySelector("#lightbox-" + uploadId + " .view-count");
        if (el) el.textContent = "👁 " + data.views_count;
    } catch(e) {}
}

/* ===========================================
   Social: Comments
   =========================================== */

async function loadComments(uploadId) {
    var container = document.getElementById("lb-comments-" + uploadId);
    if (!container) return;

    try {
        var resp = await fetch("/api/uploads/" + uploadId + "/comments");
        var data = await resp.json();
        var comments = data.comments;

        if (comments.length === 0) {
            container.innerHTML = '<p style="font-size:0.85rem;color:var(--color-text-light)">还没有评论，来写第一条吧</p>';
        } else {
            container.innerHTML = comments.map(function(c) {
                return '<div class="comment-item">' +
                    '<div class="comment-avatar">' + (c.username || "?")[0].toUpperCase() + '</div>' +
                    '<div class="comment-body">' +
                    '<span class="comment-user">' + escHtml(c.username || "匿名") + '</span>' +
                    '<span class="comment-time">' + (c.created_at || "").slice(0, 16) + '</span>' +
                    '<div class="comment-text">' + escHtml(c.content) + '</div>' +
                    '</div></div>';
            }).join("");
        }
    } catch(e) {}
}

function renderCommentForm(uploadId) {
    var container = document.getElementById("lb-comment-form-" + uploadId);
    if (!container) return;

    container.innerHTML =
        '<div class="comment-form">' +
        '<input type="text" id="comment-input-' + uploadId + '" placeholder="写评论...（需登录）" maxlength="500">' +
        '<button class="comment-submit" id="comment-submit-' + uploadId + '">发送</button>' +
        '</div>';

    document.getElementById("comment-submit-" + uploadId).addEventListener("click", function() {
        submitComment(uploadId);
    });

    document.getElementById("comment-input-" + uploadId).addEventListener("keydown", function(e) {
        if (e.key === "Enter") submitComment(uploadId);
    });
}

async function submitComment(uploadId) {
    var input = document.getElementById("comment-input-" + uploadId);
    var content = input.value.trim();
    if (!content) return;

    try {
        var resp = await fetch("/api/uploads/" + uploadId + "/comments", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ content: content }),
        });

        if (!resp.ok) {
            var err = await resp.json();
            showToast(err.error || "评论失败", "error");
            return;
        }

        input.value = "";
        loadComments(uploadId);
    } catch(e) {
        showToast("网络错误", "error");
    }
}

/* ===========================================
   Utilities
   =========================================== */

function showToast(msg, type) {
    var toast = document.querySelector(".toast");
    if (!toast) {
        toast = document.createElement("div");
        toast.className = "toast";
        document.body.appendChild(toast);
    }

    toast.textContent = msg;
    toast.className = "toast " + type + " show";

    clearTimeout(toast._timer);
    toast._timer = setTimeout(function() {
        toast.classList.remove("show");
    }, 2500);
}

function escHtml(str) {
    if (!str) return "";
    var div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

function escAttr(str) {
    return str.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

/* ===========================================
   Auth Helpers
   =========================================== */

function initRegisterForm() {
    var form = document.querySelector("[data-register-form]");
    if (!form) return;

    form.addEventListener("submit", function(e) {
        var password = form.querySelector("#password").value;
        var confirm = form.querySelector("#confirm").value;

        if (password !== confirm) {
            e.preventDefault();
            showToast("两次密码不一致", "error");
        }
    });
}

async function deleteMyUpload(uploadId) {
    if (!confirm("确认删除这条上传？此操作不可撤销。")) return;

    try {
        var resp = await fetch("/api/uploads/" + uploadId, { method: "DELETE" });
        var data = await resp.json();

        if (resp.ok) {
            showToast("已删除", "success");
            setTimeout(function() { window.location.reload(); }, 800);
        } else {
            showToast(data.error || "删除失败", "error");
        }
    } catch(e) {
        showToast("网络错误", "error");
    }
}

/* Export for inline usage */
window.deleteMyUpload = deleteMyUpload;
