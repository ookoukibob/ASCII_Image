(() => {
  const $ = (id) => document.getElementById(id);
  const fileInput = $("file-input");
  const dropzone = $("dropzone");
  const output = $("ascii-output");
  const emptyState = $("empty-state");
  const video = $("video-source");
  const canvas = $("render-canvas");
  const context = canvas.getContext("2d", { willReadFrequently: true });

  const state = {
    file: null,
    url: null,
    kind: null,
    image: null,
    playing: false,
    lastPaint: 0,
    currentMarkup: "",
    currentText: "",
    currentWidth: 0,
    currentHeight: 0,
    raf: 0,
  };

  const escapeHtml = (value) => value.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");

  function settings() {
    const width = Number($("width").value);
    const charset = $("charset").value;
    if (!charset.length) throw new Error("Character ramp cannot be empty.");
    return { width, charset, background: $("background").value, fps: Number($("fps").value) };
  }

  function render(source, config = settings()) {
    const sourceWidth = source.videoWidth || source.naturalWidth || source.width;
    const sourceHeight = source.videoHeight || source.naturalHeight || source.height;
    if (!sourceWidth || !sourceHeight) return null;

    const width = config.width;
    const height = Math.max(1, Math.round(width * sourceHeight / sourceWidth * 0.5));
    canvas.width = width;
    canvas.height = height;
    context.fillStyle = config.background;
    context.fillRect(0, 0, width, height);
    context.drawImage(source, 0, 0, width, height);
    const pixels = context.getImageData(0, 0, width, height).data;
    const chars = [];
    const textRows = [];
    const htmlRows = [];

    for (let y = 0; y < height; y++) {
      let textRow = "";
      let htmlRow = "";
      for (let x = 0; x < width; x++) {
        const offset = (y * width + x) * 4;
        const red = pixels[offset];
        const green = pixels[offset + 1];
        const blue = pixels[offset + 2];
        const luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue;
        const index = Math.round((1 - luminance / 255) * (config.charset.length - 1));
        const char = config.charset[index];
        textRow += char;
        htmlRow += '<span style="color:rgb(' + red + ',' + green + ',' + blue + ')">' + escapeHtml(char) + '</span>';
      }
      textRows.push(textRow);
      htmlRows.push(htmlRow);
    }

    return {
      text: textRows.join("\n"),
      markup: htmlRows.join("\n"),
      width,
      height,
    };
  }

  function showResult(result) {
    if (!result) return;
    state.currentMarkup = result.markup;
    state.currentText = result.text;
    state.currentWidth = result.width;
    state.currentHeight = result.height;
    output.innerHTML = result.markup;
    output.style.display = "block";
    emptyState.style.display = "none";
    $("dimensions").textContent = result.width + " × " + result.height + " CHARS";
    $("render-info").textContent = result.width * result.height + " GLYPHS";
    $("export-html").disabled = false;
    $("export-txt").disabled = false;
  }

  function renderCurrent() {
    if (state.kind === "image" && state.image) {
      showResult(render(state.image));
    } else if (state.kind === "video" && video.readyState >= 2) {
      showResult(render(video));
    }
  }

  function download(name, content, type) {
    const blob = new Blob([content], { type });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = name;
    anchor.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function htmlDocument(markup, title = "ASCII_Image") {
    const background = $("background").value;
    return '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' +
      escapeHtml(title) + '</title><style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:' +
      background + ';padding:20px}pre{margin:0;overflow:auto;max-width:100%;font:7px/1 "Cascadia Mono",Consolas,monospace;white-space:pre}</style></head><body><pre>' +
      markup + '</pre></body></html>';
  }

  async function loadFile(file) {
    if (!file) return;
    video.pause();
    if (state.url) URL.revokeObjectURL(state.url);
    state.file = file;
    state.url = URL.createObjectURL(file);
    state.playing = false;
    cancelAnimationFrame(state.raf);
    $("play-button").textContent = "▶ Play";
    $("source-name").textContent = file.name.toUpperCase();
    $("status").textContent = "LOADING";

    if (file.type.startsWith("image/")) {
      state.kind = "image";
      const image = new Image();
      image.onload = () => {
        state.image = image;
        video.hidden = true;
        $("play-button").disabled = true;
        $("export-video").disabled = true;
        $("status").textContent = "IMAGE READY";
        renderCurrent();
      };
      image.onerror = () => { $("status").textContent = "LOAD FAILED"; };
      image.src = state.url;
    } else if (file.type.startsWith("video/")) {
      state.kind = "video";
      state.image = null;
      video.src = state.url;
      video.hidden = true;
      video.onloadedmetadata = () => {
        $("play-button").disabled = false;
        $("export-video").disabled = false;
        $("status").textContent = "VIDEO READY";
        $("dimensions").textContent = Math.round(video.duration * 10) / 10 + " SEC";
        renderCurrent();
      };
      video.onerror = () => { $("status").textContent = "LOAD FAILED"; };
    } else {
      $("status").textContent = "UNSUPPORTED FILE";
    }
  }

  function animate(timestamp) {
    if (!state.playing) return;
    const interval = 1000 / settings().fps;
    if (timestamp - state.lastPaint >= interval) {
      renderCurrent();
      state.lastPaint = timestamp;
    }
    if (video.ended) {
      state.playing = false;
      $("play-button").textContent = "▶ Play";
      return;
    }
    state.raf = requestAnimationFrame(animate);
  }

  $("play-button").addEventListener("click", async () => {
    if (state.kind !== "video") return;
    if (state.playing) {
      video.pause();
      state.playing = false;
      cancelAnimationFrame(state.raf);
      $("play-button").textContent = "▶ Play";
    } else {
      try {
        await video.play();
        state.playing = true;
        state.lastPaint = 0;
        $("play-button").textContent = "Ⅱ Pause";
        state.raf = requestAnimationFrame(animate);
      } catch (error) {
        $("status").textContent = "PLAYBACK BLOCKED";
      }
    }
  });

  async function seek(videoElement, time) {
    if (Math.abs(videoElement.currentTime - time) < 0.001) return;
    await new Promise((resolve, reject) => {
      const timeout = window.setTimeout(() => reject(new Error("Video seek timed out.")), 10000);
      videoElement.addEventListener("seeked", () => {
        clearTimeout(timeout);
        resolve();
      }, { once: true });
      videoElement.currentTime = time;
    });
  }

  $("export-video").addEventListener("click", async () => {
    if (state.kind !== "video" || !Number.isFinite(video.duration)) return;
    const button = $("export-video");
    const wasPlaying = state.playing;
    video.pause();
    state.playing = false;
    cancelAnimationFrame(state.raf);
    button.disabled = true;
    button.textContent = "Rendering…";
    const config = settings();
    const fps = config.fps;
    const count = Math.min(300, Math.max(1, Math.ceil(video.duration * fps)));
    const sampleStep = video.duration / count;
    const frames = [];
    const originalTime = video.currentTime;
    try {
      for (let index = 0; index < count; index++) {
        await seek(video, Math.min(index * sampleStep, Math.max(0, video.duration - 0.02)));
        const frame = render(video, config);
        if (frame) frames.push(frame.markup);
        button.textContent = "Rendering " + (index + 1) + "/" + count;
      }
      const interval = Math.round(1000 / (frames.length / video.duration));
      const encodedFrames = JSON.stringify(frames);
      const doc = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ASCII_Image — ' +
        escapeHtml(state.file.name) + '</title><style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:' +
        config.background + ';padding:20px}pre{margin:0;overflow:auto;max-width:100%;font:7px/1 "Cascadia Mono",Consolas,monospace;white-space:pre}</style></head><body><pre id="frame"></pre><script>' +
        'const frames=' + encodedFrames + ';let i=0;const el=document.getElementById("frame");function draw(){el.innerHTML=frames[i];i=(i+1)%frames.length}draw();setInterval(draw,' + interval + ');' +
        '<\/script></body></html>';
      download(state.file.name.replace(/\.[^.]+$/, "") + "-ascii.html", doc, "text/html;charset=utf-8");
      $("status").textContent = "VIDEO EXPORTED";
    } catch (error) {
      $("status").textContent = "EXPORT FAILED";
      alert(error.message);
    } finally {
      await seek(video, Math.min(originalTime, Math.max(0, video.duration - 0.02))).catch(() => {});
      button.disabled = false;
      button.textContent = "Export video HTML";
      if (wasPlaying) {
        await video.play().catch(() => {});
        state.playing = true;
        state.raf = requestAnimationFrame(animate);
        $("play-button").textContent = "Ⅱ Pause";
      } else {
        renderCurrent();
      }
    }
  });

  $("export-html").addEventListener("click", () => {
    if (state.currentMarkup) download("ascii-image.html", htmlDocument(state.currentMarkup), "text/html;charset=utf-8");
  });
  $("export-txt").addEventListener("click", () => {
    if (state.currentText) download("ascii-image.txt", state.currentText, "text/plain;charset=utf-8");
  });

  fileInput.addEventListener("change", (event) => loadFile(event.target.files[0]));
  for (const id of ["width", "charset", "background"]) {
    $(id).addEventListener(id === "charset" ? "input" : "input", () => {
      $("width-value").textContent = $("width").value;
      $("background-value").textContent = $("background").value.toUpperCase();
      if (state.kind) renderCurrent();
    });
  }
  $("fps").addEventListener("input", () => {
    $("fps-value").textContent = $("fps").value + " FPS";
  });
  video.addEventListener("loadeddata", () => renderCurrent());\n  video.addEventListener("seeked", () => {
    if (!state.playing) renderCurrent();
  });
  video.addEventListener("pause", () => {
    if (!state.playing) renderCurrent();
  });

  for (const eventName of ["dragenter", "dragover"]) {
    dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.add("dragover");
    });
  }
  for (const eventName of ["dragleave", "drop"]) {
    dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.remove("dragover");
    });
  }
  dropzone.addEventListener("drop", (event) => loadFile(event.dataTransfer.files[0]));

  $("width-value").textContent = $("width").value;
  $("fps-value").textContent = $("fps").value + " FPS";
  $("background-value").textContent = $("background").value.toUpperCase();
})();
