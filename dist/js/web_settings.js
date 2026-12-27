(function initSecretInputs() {
    const ids = ['custom_tts_key','llm_api_key','vlm_api_key','ha_key','qq_app_secret','dingding_client_secret','dingding_webhook_key','feishu_webhook_key','device_password'];
    ids.forEach((id) => {
        const input = document.getElementById(id);
        if (!input) return;
        input.setAttribute('type', 'password');
        input.setAttribute('autocomplete', 'off');
        input.removeAttribute('placeholder');
        const wrap = document.createElement('div');
        wrap.className = 'secret-wrap';
        input.parentNode.insertBefore(wrap, input);
        wrap.appendChild(input);
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'secret-eye';
        btn.title = '显示';
        btn.innerHTML = ico('eye');
        btn.addEventListener('click', () => {
            const visible = input.type === 'text';
            input.type = visible ? 'password' : 'text';
            btn.innerHTML = ico(visible ? 'eye' : 'eye-off');
            btn.title = visible ? '显示' : '隐藏';
            input.focus();
        });
        wrap.appendChild(btn);
    });
})();
function wifiIconName(percent) {
    if (percent === undefined || percent === null || percent <= 0) return 'wifi-off';
    return 'wifi-' + (percent >= 75 ? 4 : (percent >= 50 ? 3 : (percent >= 25 ? 2 : 1)));
}
async function loadAllSettings() {
    try {
        const res = await fetch('/api/settings');
        const config = await res.json();
        setToggle('wifi_switch', config.wifi_switch === 'on');
        setToggle('bt_switch', config.bt_switch === 'on');
        setValue('router_ip', config.router_ip);
        setValue('net_num', config.net_num);
        setSelect('drive_mode', config.drive_mode);
        setSelect('sensor_mode', config.sensor_mode);
        setValue('ugv_robot_port', config.ugv_robot_port);
        setSelect('ugv_move_gear', String(config.ugv_move_gear));
        setSelect('ugv_rotate_gear', String(config.ugv_rotate_gear));
        setToggle('drive_voice_switch', config.drive_voice_switch === 'on');
        setToggle('engine_sound_switch', config.engine_sound_switch === 'on');
        setToggle('reverse_beep_switch', config.reverse_beep_switch === 'on');
        setToggle('welcome_sound_switch', config.welcome_sound_switch === 'on');
        setToggle('ui_sound_switch', config.ui_sound_switch === 'on');
        setValue('cam_num', config.cam_num);
        setToggle('cam_switch', config.cam_switch === 'on');
        setToggle('vision_radar_switch', config.vision_radar_switch === 'on');
        setValue('yolo_model_path', config.yolo_model_path);
        setToggle('lidar_switch', config.lidar_switch === 'on');
        setValue('lidar_port', config.lidar_port);
        setToggle('gnss_switch', config.gnss_switch === 'on');
        setValue('gnss_port', config.gnss_port);
        setToggle('aeb_switch', config.aeb_switch === 'on');
        setToggle('aeb_snapshot_switch', config.aeb_snapshot_switch === 'on');
        setValue('aeb_threshold_vision_radar', config.aeb_threshold_vision_radar);
        setValue('aeb_threshold_lidar', config.aeb_threshold_lidar);
        setToggle('fcw_switch', config.fcw_switch === 'on');
        setValue('fcw_threshold_vision_radar', config.fcw_threshold_vision_radar);
        setValue('fcw_threshold_lidar', config.fcw_threshold_lidar);
        setValue('acc_threshold_vision_radar', config.acc_threshold_vision_radar);
        setValue('acc_threshold_lidar', config.acc_threshold_lidar);
        setToggle('tsr_switch', config.tsr_switch === 'on');
        setValue('mic_num', config.mic_num);
        setToggle('voice_switch', config.voice_switch === 'on');
        setToggle('voiceprint_switch', config.voiceprint_switch === 'on');
        setValue('wake_word', config.wake_word);
        setValue('asst_name', config.asst_name);
        setSelect('intent_recog_mode', config.intent_recog_mode);
        setToggle('long_term_memory_switch', config.long_term_memory_switch === 'on');
        setSelect('long_term_memory_quality', config.long_term_memory_quality || '高');
        setSelect('prefer_tts', config.prefer_tts);
        setSelect('edge_speaker', config.edge_speaker);
        setSelect('edge_rate', config.edge_rate);
        setSelect('edge_pitch', config.edge_pitch);
        setValue('vits_model_name', config.vits_model_name);
        setSelect('tts_input_mode', config.tts_input_mode);
        setValue('omnivoice_api', config.omnivoice_api);
        setValue('omnivoice_design_text', config.omnivoice_design_text);
        setValue('ref_audio_path', config.ref_audio_path);
        setValue('tts_prompt', config.tts_prompt);
        setValue('custom_tts_url', config.custom_tts_url);
        setValue('custom_tts_model', config.custom_tts_model);
        setValue('custom_tts_voice', config.custom_tts_voice);
        setValue('custom_tts_key', config.custom_tts_key);
        setValue('local_ming3_tts_url', config.local_ming3_tts_url);
        setValue('free_design_text', config.free_design_text);
        setSelect('bdfy_rate', config.bdfy_rate);
        setSelect('bdfy_lang', config.bdfy_lang);
        setValue('llm_base_url', config.llm_base_url);
        setValue('llm_api_key', config.llm_api_key);
        setValue('llm_model', config.llm_model);
        setValue('vlm_base_url', config.vlm_base_url);
        setValue('vlm_api_key', config.vlm_api_key);
        setValue('vlm_model', config.vlm_model);
        setSelect('memory_length', config.memory_length);
        setValue('prompt', config.prompt);
        setValue('ha_api', config.ha_api);
        setValue('ha_key', config.ha_key);
        setValue('entity_id_lamp', config.entity_id_lamp);
        setValue('entity_id_fan', config.entity_id_fan);
        setValue('entity_id_plug', config.entity_id_plug);
        setToggle('qq_switch', config.qq_switch === 'on');
        setValue('qq_app_id', config.qq_app_id);
        setValue('qq_app_secret', config.qq_app_secret);
        setToggle('dingding_switch', config.dingding_switch === 'on');
        setValue('dingding_client_id', config.dingding_client_id);
        setValue('dingding_client_secret', config.dingding_client_secret);
        setToggle('notify_switch', config.notify_switch === 'on');
        setValue('dingding_webhook_key', config.dingding_webhook_key || '');
        setValue('feishu_webhook_key', config.feishu_webhook_key || '');
        setValue('username', config.username);
        setValue('vrm_model_name', config.vrm_model_name);
        setValue('music_path', config.music_path);
        setValue('weather_city', config.weather_city);
        setToggle('open_home_web_switch', config.open_home_web_switch === 'on');
        setValue('web_port', config.web_port);
        setSelect('http_type', config.http_type);
        setValue('device_password', config.device_password);
        setValue('rear_cam_num', config.rear_cam_num);
        setToggle('rear_cam_switch', config.rear_cam_switch === 'on');
        setToggle('rear_vision_radar_switch', config.rear_vision_radar_switch === 'on');
        setToggle('rear_aeb_switch', config.rear_aeb_switch === 'on');
        setValue('rear_aeb_threshold_vision_radar', config.rear_aeb_threshold_vision_radar);
        setToggle('rear_rcw_switch', config.rear_rcw_switch === 'on');
        setValue('rear_rcw_threshold_vision_radar', config.rear_rcw_threshold_vision_radar);
        setToggle('sentinel_switch', config.sentinel_switch === 'on');
        setValue('sentinel_interval', config.sentinel_interval);
        setValue('sentinel_min_height_ratio', config.sentinel_min_height_ratio);
    } catch (e) {
        console.error('加载配置失败:', e);
        showToast('加载配置失败', true);
    }
}
function setToggle(id, value) {
    const el = document.getElementById(id);
    if (el) el.classList.toggle('on', value);
}
function setValue(id, value) {
    const el = document.getElementById(id);
    if (el) el.value = value !== undefined && value !== null ? value : '';
}
function setSelect(id, value) {
    const el = document.getElementById(id);
    if (el) el.value = value !== undefined && value !== null ? String(value) : '';
}
function getToggle(id) {
    const el = document.getElementById(id);
    return el ? el.classList.contains('on') : false;
}
function getValue(id) {
    const el = document.getElementById(id);
    return el ? el.value : '';
}
function getSelect(id) {
    const el = document.getElementById(id);
    return el ? el.value : '';
}
async function saveAllSettings() {
    const devicePwd = String(getValue('device_password') || '').trim();
    if (!devicePwd) {
        showToast('\ue021 车机登录密码不能为空', true);
        return;
    }
    if (devicePwd.length < 4) {
        showToast('\ue021 车机登录密码至少 4 位', true);
        return;
    }
    const webPort = parseInt(getValue('web_port'));
    if (!webPort || webPort < 1 || webPort > 65535) {
        showToast('\ue021 网页端口必须在 1-65535 之间', true);
        return;
    }
    const sentinelInterval = parseInt(getValue('sentinel_interval'));
    const sentinelMinRatio = parseFloat(getValue('sentinel_min_height_ratio'));
    const config = {
        wifi_switch: getToggle('wifi_switch') ? 'on' : 'off',
        bt_switch: getToggle('bt_switch') ? 'on' : 'off',
        router_ip: getValue('router_ip'),
        net_num: parseInt(getValue('net_num')),
        drive_mode: getSelect('drive_mode'),
        sensor_mode: getSelect('sensor_mode'),
        ugv_robot_port: getValue('ugv_robot_port'),
        ugv_move_gear: parseInt(getSelect('ugv_move_gear')),
        ugv_rotate_gear: parseInt(getSelect('ugv_rotate_gear')),
        drive_voice_switch: getToggle('drive_voice_switch') ? 'on' : 'off',
        engine_sound_switch: getToggle('engine_sound_switch') ? 'on' : 'off',
        reverse_beep_switch: getToggle('reverse_beep_switch') ? 'on' : 'off',
        welcome_sound_switch: getToggle('welcome_sound_switch') ? 'on' : 'off',
        ui_sound_switch: getToggle('ui_sound_switch') ? 'on' : 'off',
        cam_num: parseInt(getValue('cam_num')),
        cam_switch: getToggle('cam_switch') ? 'on' : 'off',
        vision_radar_switch: getToggle('vision_radar_switch') ? 'on' : 'off',
        yolo_model_path: getValue('yolo_model_path'),
        lidar_switch: getToggle('lidar_switch') ? 'on' : 'off',
        lidar_port: getValue('lidar_port'),
        gnss_switch: getToggle('gnss_switch') ? 'on' : 'off',
        gnss_port: getValue('gnss_port'),
        aeb_switch: getToggle('aeb_switch') ? 'on' : 'off',
        aeb_snapshot_switch: getToggle('aeb_snapshot_switch') ? 'on' : 'off',
        aeb_threshold_vision_radar: parseFloat(getValue('aeb_threshold_vision_radar')),
        aeb_threshold_lidar: parseInt(getValue('aeb_threshold_lidar')),
        fcw_switch: getToggle('fcw_switch') ? 'on' : 'off',
        fcw_threshold_vision_radar: parseFloat(getValue('fcw_threshold_vision_radar')),
        fcw_threshold_lidar: parseInt(getValue('fcw_threshold_lidar')),
        acc_threshold_vision_radar: parseFloat(getValue('acc_threshold_vision_radar')),
        acc_threshold_lidar: parseInt(getValue('acc_threshold_lidar')),
        tsr_switch: getToggle('tsr_switch') ? 'on' : 'off',
        mic_num: parseInt(getValue('mic_num')),
        voice_switch: getToggle('voice_switch') ? 'on' : 'off',
        voiceprint_switch: getToggle('voiceprint_switch') ? 'on' : 'off',
        wake_word: getValue('wake_word'),
        asst_name: getValue('asst_name'),
        intent_recog_mode: getSelect('intent_recog_mode'),
        long_term_memory_switch: getToggle('long_term_memory_switch') ? 'on' : 'off',
        long_term_memory_quality: getSelect('long_term_memory_quality'),
        prefer_tts: getSelect('prefer_tts'),
        edge_speaker: getSelect('edge_speaker'),
        edge_rate: getSelect('edge_rate'),
        edge_pitch: getSelect('edge_pitch'),
        vits_model_name: getValue('vits_model_name'),
        tts_input_mode: getSelect('tts_input_mode'),
        omnivoice_api: getValue('omnivoice_api'),
        omnivoice_design_text: getValue('omnivoice_design_text'),
        ref_audio_path: getValue('ref_audio_path'),
        tts_prompt: getValue('tts_prompt'),
        custom_tts_url: getValue('custom_tts_url'),
        custom_tts_model: getValue('custom_tts_model'),
        custom_tts_voice: getValue('custom_tts_voice'),
        custom_tts_key: getValue('custom_tts_key'),
        local_ming3_tts_url: getValue('local_ming3_tts_url'),
        free_design_text: getValue('free_design_text'),
        bdfy_rate: parseInt(getSelect('bdfy_rate')),
        bdfy_lang: getSelect('bdfy_lang'),
        llm_base_url: getValue('llm_base_url'),
        llm_api_key: getValue('llm_api_key'),
        llm_model: getValue('llm_model'),
        vlm_base_url: getValue('vlm_base_url'),
        vlm_api_key: getValue('vlm_api_key'),
        vlm_model: getValue('vlm_model'),
        memory_length: getSelect('memory_length'),
        prompt: getValue('prompt'),
        ha_api: getValue('ha_api'),
        ha_key: getValue('ha_key'),
        entity_id_lamp: getValue('entity_id_lamp'),
        entity_id_fan: getValue('entity_id_fan'),
        entity_id_plug: getValue('entity_id_plug'),
        qq_switch: getToggle('qq_switch') ? 'on' : 'off',
        qq_app_id: getValue('qq_app_id'),
        qq_app_secret: getValue('qq_app_secret'),
        dingding_switch: getToggle('dingding_switch') ? 'on' : 'off',
        dingding_client_id: getValue('dingding_client_id'),
        dingding_client_secret: getValue('dingding_client_secret'),
        notify_switch: getToggle('notify_switch') ? 'on' : 'off',
        dingding_webhook_key: getValue('dingding_webhook_key').trim(),
        feishu_webhook_key: getValue('feishu_webhook_key').trim(),
        username: getValue('username'),
        vrm_model_name: getValue('vrm_model_name'),
        music_path: getValue('music_path'),
        weather_city: getValue('weather_city'),
        open_home_web_switch: getToggle('open_home_web_switch') ? 'on' : 'off',
        web_port: webPort,
        http_type: getSelect('http_type'),
        device_password: devicePwd,
        rear_cam_num: parseInt(getValue('rear_cam_num')),
        rear_cam_switch: getToggle('rear_cam_switch') ? 'on' : 'off',
        rear_vision_radar_switch: getToggle('rear_vision_radar_switch') ? 'on' : 'off',
        rear_aeb_switch: getToggle('rear_aeb_switch') ? 'on' : 'off',
        rear_aeb_threshold_vision_radar: parseFloat(getValue('rear_aeb_threshold_vision_radar')),
        rear_rcw_switch: getToggle('rear_rcw_switch') ? 'on' : 'off',
        rear_rcw_threshold_vision_radar: parseFloat(getValue('rear_rcw_threshold_vision_radar')),
        sentinel_switch: getToggle('sentinel_switch') ? 'on' : 'off',
        sentinel_interval: sentinelInterval,
        sentinel_min_height_ratio: sentinelMinRatio
    };
    try {
        const res = await fetch('/api/settings/save', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });
        const result = await res.json();
        if (result.status === 'success') {
            if (result.restart_required) {
                showToast('\ue07d 设置已保存，部分项需重启生效');
                showRestartModal(result.restart_fields || []);
            } else {
                showToast('\ue013 设置已保存并立即生效');
            }
        } else {
            showToast('\ue021 保存失败: ' + (result.message || '未知错误'), true);
        }
    } catch (e) {
        console.error('保存配置失败:', e);
        showToast('\ue021 保存失败: ' + e.message, true);
    }
}
function showToast(msg, isError) {
    let toast = document.getElementById('saveToast');
    if (!toast) {
        toast = document.createElement('div');
        toast.id = 'saveToast';
        toast.className = 'save-toast';
        document.body.appendChild(toast);
    }
    toast.textContent = msg;
    toast.className = 'save-toast' + (isError ? ' error' : '') + ' show';
    clearTimeout(toast._timer);
    toast._timer = setTimeout(() => {
        toast.classList.remove('show');
    }, 4000);
}
function showRestartModal(fields) {
    const overlay = document.getElementById('restartModalOverlay');
    const body = document.getElementById('restartModalBody');
    if (!overlay || !body) return;
    const list = fields.map(f => `<code>${f}</code>`).join(' ');
    body.innerHTML = `以下设置已保存，但需要 <strong>重启车机</strong> 后才能生效：<br>${list}`;
    overlay.classList.add('show');
}
document.querySelectorAll('.toggle-switch').forEach(el => {
    el.addEventListener('click', function(e) {
        e.stopPropagation();
        this.classList.toggle('on');
    });
});
async function updateBluetoothStatus() {
    try {
        const statusEl = document.getElementById('bluetooth-status-text');
        if (!statusEl) return;
        const res = await fetch('/api/bluetooth/status');
        const data = await res.json();
        if (data.best_signal && data.best_signal.name) {
            let signalClass = '';
            if (data.best_signal.signal_percent >= 33) signalClass = '强';
            else if (data.best_signal.signal_percent >= 17) signalClass = '中';
            else signalClass = '弱';
            statusEl.innerHTML = `${escapeHtml(data.best_signal.name)} (${ico('bluetooth')} ${signalClass} ${data.best_signal.signal_percent}%) <span class="arrow">></span>`;
        } else {
            statusEl.innerHTML = `未发现设备 <span class="arrow">></span>`;
        }
    } catch (e) {
        console.error(e);
        const statusEl = document.getElementById('bluetooth-status-text');
        if (statusEl) statusEl.innerHTML = `获取失败 <span class="arrow">></span>`;
    }
}
async function updateStorageInfo() {
    try {
        const res = await fetch('/api/storage');
        const data = await res.json();
        const storageEl = document.getElementById('storage-value');
        if (storageEl && data) {
            storageEl.innerHTML = `
                ${data.display}
                <div class="memory-bar-container">
                    <div class="memory-bar-fill" style="width: ${data.percent}%; background: #007aff;"></div>
                </div>
                <span class="memory-percent">(${data.percent}%)</span>
            `;
        }
    } catch (e) {
        console.error('获取存储信息失败:', e);
        const storageEl = document.getElementById('storage-value');
        if (storageEl) storageEl.innerHTML = `获取失败`;
    }
}
async function loadSystemInfo() {
    try {
        const res = await fetch('/api/system-info');
        const data = await res.json();
        const memoryEl = document.getElementById('memory-info');
        const snEl = document.getElementById('sn-info');
        if (memoryEl) {
            if (data.memory && !data.error) {
                memoryEl.innerHTML = `
                    ${data.memory}
                    <div class="memory-bar-container">
                        <div class="memory-bar-fill" style="width: ${data.memory_percent}%"></div>
                    </div>
                    <span class="memory-percent">(${data.memory_percent}%)</span>
                `;
            } else {
                memoryEl.textContent = '获取失败';
            }
        }
        if (snEl) snEl.textContent = data.sn || '未知';
    } catch (e) {
        console.error('获取系统信息失败:', e);
        const memoryEl = document.getElementById('memory-info');
        const snEl = document.getElementById('sn-info');
        if (memoryEl) memoryEl.textContent = '获取失败';
        if (snEl) snEl.textContent = '获取失败';
    }
}
async function loadMaintenance() {
    try {
        const res = await fetch('/api/maintenance/status');
        const d = await res.json();
        const lastEl = document.getElementById('maintenance-last');
        const nextEl = document.getElementById('maintenance-next');
        const daysEl = document.getElementById('maintenance-days');
        if (lastEl) lastEl.textContent = d.last_date || '--';
        if (nextEl) nextEl.textContent = d.next_date || '--';
        if (daysEl) {
            if (d.is_due) {
                daysEl.innerHTML = `<span style="color:#ff3b30;font-weight:700;">\ue07d 已到期，请尽快保养</span>`;
            } else {
                daysEl.innerHTML = `<span style="color:#007aff;font-weight:700;">还有 ${d.days_left} 天</span>`;
            }
        }
    } catch (e) {
        console.error('获取保养信息失败:', e);
    }
}
async function resetMaintenance() {
    if (!confirm('确认已完成本次保养吗？将重置保养倒计时。')) return;
    try {
        await fetch('/api/maintenance/reset', { method: 'POST' });
        await loadMaintenance();
        showToast('\ue013 已重置保养周期');
    } catch (e) {
        showToast('\ue021 重置失败', true);
    }
}
async function loadWifiList() {
    const listContainer = document.getElementById('wifiList');
    const statsContainer = document.getElementById('wifiStats');
    listContainer.innerHTML = '<div class="loading">扫描中，请稍候...</div>';
    statsContainer.innerHTML = '正在获取网络信息...';
    try {
        const res = await fetch('/api/wifi/scan');
        const data = await res.json();
        if (data.error) {
            listContainer.innerHTML = `<div class="loading">WLAN 不可用: ${data.error}</div>`;
            statsContainer.innerHTML = '';
            return;
        }
        const stats = data.stats;
        statsContainer.innerHTML = `
            <span>\ue053 总数: ${data.total}</span>
            <span>${ico('wifi-4')} 2.4G: ${stats['2.4G']} | 5.2G: ${stats['5.2G']} | 5.8G: ${stats['5.8G']}</span>
            <span>\ue075 不安全网络: ${stats.unsafe}</span>
            <span>\ue00a 运营商: 移动:${stats.cmcc} | 电信:${stats.chinanet} | 联通:${stats.cu} | 广电:${stats.hitv}</span>
        `;
        if (data.networks.length === 0) {
            listContainer.innerHTML = '<div class="loading">未扫描到任何网络</div>';
            return;
        }
        listContainer.innerHTML = '';
        data.networks.forEach(net => {
            const item = document.createElement('div');
            item.className = 'device-item';
            let signalClass = '';
            if (net.signal_percent >= 66) signalClass = 'signal-strong';
            else if (net.signal_percent >= 33) signalClass = 'signal-mid';
            else signalClass = 'signal-weak';
            item.innerHTML = `
                <div class="device-info">
                    <div class="device-name">${escapeHtml(net.ssid)} ${net.secure === 'open' ? '\ue075' : '\ue03a'}</div>
                    <div class="device-detail">厂商: ${escapeHtml(net.manuf)} | ${net.freq} MHz</div>
                </div>
                <div class="device-signal ${signalClass}">${ico(wifiIconName(net.signal_percent))} ${net.signal} dBm (${net.signal_percent}%)</div>
            `;
            listContainer.appendChild(item);
        });
    } catch (e) {
        console.error(e);
        listContainer.innerHTML = '<div class="loading">加载失败，请重试</div>';
        statsContainer.innerHTML = '';
    }
}
async function loadBluetoothList() {
    const listContainer = document.getElementById('bluetoothList');
    const statsContainer = document.getElementById('bluetoothStats');
    listContainer.innerHTML = '<div class="loading">扫描蓝牙设备中，请稍候...</div>';
    statsContainer.innerHTML = '正在扫描蓝牙设备...';
    try {
        const res = await fetch('/api/bluetooth/scan');
        const data = await res.json();
        if (data.error) {
            listContainer.innerHTML = `<div class="loading">错误: ${data.error}</div>`;
            statsContainer.innerHTML = '';
            return;
        }
        statsContainer.innerHTML = `<span>\ue03f 发现设备: ${data.count} 个</span>`;
        if (data.devices.length === 0) {
            listContainer.innerHTML = '<div class="loading">未发现任何蓝牙设备</div>';
            return;
        }
        listContainer.innerHTML = '';
        data.devices.forEach(device => {
            const item = document.createElement('div');
            item.className = 'device-item';
            let signalClass = '';
            if (device.signal_percent >= 33) signalClass = 'signal-strong';
            else if (device.signal_percent >= 17) signalClass = 'signal-mid';
            else signalClass = 'signal-weak';
            item.innerHTML = `
                <div class="device-info">
                    <div class="device-name">${escapeHtml(device.name)}</div>
                    <div class="device-detail">厂商: ${escapeHtml(device.manuf)}</div>
                </div>
                <div class="device-signal ${signalClass}">${device.rssi} dBm (${device.signal_percent}%)</div>
            `;
            listContainer.appendChild(item);
        });
    } catch (e) {
        console.error(e);
        listContainer.innerHTML = '<div class="loading">加载失败，请重试</div>';
        statsContainer.innerHTML = '';
    }
}
function escapeHtml(text) {
    if (!text) return '';
    return String(text).replace(/[&<>]/g, function(m) {
        if (m === '&') return '&amp;';
        if (m === '<') return '&lt;';
        if (m === '>') return '&gt;';
        return m;
    });
}
const wifiModal = document.getElementById('wifiModal');
const wifiSettingItem = document.getElementById('wifi_detail_trigger');
const closeWifiModal = document.getElementById('closeWifiModal');
const refreshWifiBtn = document.getElementById('refreshWifiBtn');
if (wifiSettingItem) {
    wifiSettingItem.addEventListener('click', () => {
        wifiModal.classList.add('active');
        loadWifiList();
    });
}
if (closeWifiModal) {
    closeWifiModal.addEventListener('click', () => wifiModal.classList.remove('active'));
}
if (refreshWifiBtn) {
    refreshWifiBtn.addEventListener('click', loadWifiList);
}
if (wifiModal) {
    wifiModal.addEventListener('click', (e) => {
        if (e.target === wifiModal) wifiModal.classList.remove('active');
    });
}
const bluetoothModal = document.getElementById('bluetoothModal');
const bluetoothSettingItem = document.getElementById('bluetooth_detail_trigger');
const closeBluetoothModal = document.getElementById('closeBluetoothModal');
const refreshBluetoothBtn = document.getElementById('refreshBluetoothBtn');
if (bluetoothSettingItem) {
    bluetoothSettingItem.addEventListener('click', () => {
        bluetoothModal.classList.add('active');
        loadBluetoothList();
    });
}
if (closeBluetoothModal) {
    closeBluetoothModal.addEventListener('click', () => bluetoothModal.classList.remove('active'));
}
if (refreshBluetoothBtn) {
    refreshBluetoothBtn.addEventListener('click', loadBluetoothList);
}
if (bluetoothModal) {
    bluetoothModal.addEventListener('click', (e) => {
        if (e.target === bluetoothModal) bluetoothModal.classList.remove('active');
    });
}
document.getElementById('saveAllSettings').addEventListener('click', saveAllSettings);
document.getElementById('freeApiBtn').addEventListener('click', () => {
    window.open('https://mewco-ai.github.io/tutorial/freeapi/', '_blank');
});
const sidebarItems = document.querySelectorAll('.sidebar-item');
const contentPages = document.querySelectorAll('.content-page');
sidebarItems.forEach(item => {
    item.addEventListener('click', () => {
        sidebarItems.forEach(i => i.classList.remove('active'));
        contentPages.forEach(p => p.classList.remove('active'));
        item.classList.add('active');
        const pageId = item.dataset.page;
        const targetPage = document.getElementById(pageId);
        if (targetPage) targetPage.classList.add('active');
        if (pageId === 'system') {
            loadMaintenance();
        }
    });
});
loadAllSettings();
updateBluetoothStatus();
updateStorageInfo();
loadSystemInfo();
loadMaintenance();
setInterval(updateBluetoothStatus, 30000);
setInterval(updateStorageInfo, 600000);
setInterval(loadMaintenance, 3600000);