const scanBtn = document.getElementById('scanBtn');
const rootPathInput = document.getElementById('rootPath');
const videoGrid = document.getElementById('videoGrid');
const stats = document.getElementById('stats');
const searchInput = document.getElementById('searchInput');
const tpl = document.getElementById('videoCardTemplate');

let allVideos = [];

function setStats(text) {
  stats.textContent = text;
}

function renderVideos(videos) {
  videoGrid.innerHTML = '';

  if (!videos.length) {
    videoGrid.innerHTML = '<div class="panel" style="padding: 20px; color: #5f6b7a;">没有找到匹配的视频</div>';
    return;
  }

  for (const video of videos) {
    const node = tpl.content.cloneNode(true);
    node.querySelector('.video-name').textContent = video.name;
    node.querySelector('.video-size').textContent = `${video.size_mb} MB`;
    node.querySelector('.video-folder').textContent = video.folder;
    node.querySelector('.duration').textContent = `时长 ${video.duration_text}`;
    node.querySelector('.resolution').textContent = `分辨率 ${video.width}x${video.height}`;

    const framesEl = node.querySelector('.frames');
    const button = node.querySelector('.extract-btn');

    framesEl.innerHTML = '<div class="frame-empty">等待提取</div>';

    button.addEventListener('click', async () => {
      button.disabled = true;
      button.textContent = '提取中...';

      try {
        const resp = await fetch('/api/keyframes', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ video_path: video.path, max_frames: 6 }),
        });

        const data = await resp.json();
        if (!resp.ok || !data.ok) {
          throw new Error(data.error || '提取失败');
        }

        framesEl.innerHTML = '';
        if (!data.frames.length) {
          framesEl.innerHTML = '<div class="frame-empty">无法提取帧</div>';
        } else {
          for (const url of data.frames) {
            const img = document.createElement('img');
            img.src = url;
            img.loading = 'lazy';
            framesEl.appendChild(img);
          }
        }
      } catch (err) {
        framesEl.innerHTML = `<div class="frame-empty">${err.message}</div>`;
      } finally {
        button.disabled = false;
        button.textContent = '提取关键帧';
      }
    });

    videoGrid.appendChild(node);
  }
}

async function scanVideos() {
  const root = rootPathInput.value.trim();
  if (!root) {
    setStats('请输入目录路径');
    return;
  }

  setStats('扫描中，请稍候...');
  scanBtn.disabled = true;

  try {
    const resp = await fetch(`/api/videos?root=${encodeURIComponent(root)}`);
    const data = await resp.json();

    if (!resp.ok || !data.ok) {
      throw new Error(data.error || '扫描失败');
    }

    allVideos = data.videos;
    renderVideos(allVideos);
    setStats(`已找到 ${data.count} 个视频`);
  } catch (err) {
    setStats(`错误：${err.message}`);
    renderVideos([]);
  } finally {
    scanBtn.disabled = false;
  }
}

scanBtn.addEventListener('click', scanVideos);

searchInput.addEventListener('input', () => {
  const keyword = searchInput.value.trim().toLowerCase();
  if (!keyword) {
    renderVideos(allVideos);
    return;
  }

  const filtered = allVideos.filter((v) => v.name.toLowerCase().includes(keyword));
  renderVideos(filtered);
});

rootPathInput.value = 'D:\\';

