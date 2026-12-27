import time
import psutil
import config as cfg
import function as funct
from serial import Serial

ugv_robot_data = {'battery_percent': "0%", 'speed_x': "0 km/h", 'speed_y': "0 km/h", 'acc_x': "0 m/s²",
                  'acc_y': "0 m/s²", 'acc_z': "0 m/s²", 'gyro_x': "0 °/s", 'gyro_y': "0 °/s", 'gyro_z': "0 °/s"}
simulated_speed_x = 0.0
simulated_target_speed = 0.0
simulated_accelerating = False
last_acceleration_time = 0
pending_reverse_target = None
is_stopping_for_reverse = False
drive_mode = cfg.drive_mode
if drive_mode == "eco":
    ACCELERATION_RATE = 2.37
elif drive_mode == "sport":
    ACCELERATION_RATE = 9.48
else:
    ACCELERATION_RATE = 4.74
handbrake_state = True


def _handbrake_error():
    if handbrake_state:
        return {"status": "error", "message": "车辆处于P档（手刹已拉起），请先释放手刹后再操作"}
    return None


def update_simulated_speed(target_speed):
    global simulated_speed_x, simulated_target_speed, simulated_accelerating, last_acceleration_time, pending_reverse_target, is_stopping_for_reverse
    if simulated_speed_x > 0 > target_speed:
        simulated_target_speed = 0
        simulated_accelerating = True
        last_acceleration_time = time.time()
        pending_reverse_target = target_speed
        is_stopping_for_reverse = True
    else:
        simulated_target_speed = target_speed
        if target_speed != 0:
            simulated_accelerating = True
            last_acceleration_time = time.time()
        else:
            simulated_accelerating = False
            simulated_speed_x = target_speed
        pending_reverse_target = None
        is_stopping_for_reverse = False


def update_acceleration():
    global simulated_speed_x, simulated_target_speed, simulated_accelerating, last_acceleration_time, pending_reverse_target, is_stopping_for_reverse
    if not simulated_accelerating:
        return
    current_time = time.time()
    elapsed = current_time - last_acceleration_time
    if is_stopping_for_reverse and abs(simulated_speed_x) < 0.01 and pending_reverse_target is not None:
        simulated_target_speed = pending_reverse_target
        is_stopping_for_reverse = False
        pending_reverse_target = None
        last_acceleration_time = current_time
        return
    target_kmh = simulated_target_speed * 3.6
    current_kmh = simulated_speed_x * 3.6
    if current_kmh < target_kmh - 0.1:
        new_kmh = min(current_kmh + ACCELERATION_RATE * elapsed, target_kmh)
        simulated_speed_x = new_kmh / 3.6
        last_acceleration_time = current_time
    elif current_kmh > target_kmh + 0.1:
        new_kmh = max(current_kmh - ACCELERATION_RATE * elapsed, target_kmh)
        simulated_speed_x = new_kmh / 3.6
        last_acceleration_time = current_time
    else:
        simulated_speed_x = simulated_target_speed
        simulated_accelerating = False
        if not is_stopping_for_reverse:
            pending_reverse_target = None


def build_simulated_robot_data():
    global simulated_speed_x
    update_acceleration()
    try:
        cell_percent = int(psutil.sensors_battery().percent)
    except:
        cell_percent = 100
    return {
        'battery_percent': f"{cell_percent}%", 'battery_raw': cell_percent,
        'speed_x': f"{simulated_speed_x * 3.6:.2f} km/h", 'speed_y': "0.00 km/h", 'speed_z': "0.00 °/s",
        'acc_x': "0.00 m/s²", 'acc_y': "0.00 m/s²", 'acc_z': "0.00 m/s²", 'gyro_x': "0.00 °/s", 'gyro_y': "0.00 °/s",
        'gyro_z': "0.00 °/s"}


def _to_i16(high, low):
    value = int(high + low, 16)
    return value - 0x10000 if value > 32767 else value


def parse_data(bytes_list):
    if bytes_list.startswith("7b") and bytes_list.endswith("7d") and len(bytes_list) == 48:
        bytes_list = ' '.join(bytes_list[i:i + 2] for i in range(0, len(bytes_list), 2))
        bytes_list = bytes_list.split()
        speed_x = _to_i16(bytes_list[2], bytes_list[3]) * 0.001 * 3.6
        speed_y = _to_i16(bytes_list[4], bytes_list[5]) * 0.001 * 3.6
        speed_z = _to_i16(bytes_list[6], bytes_list[7]) * 0.0573
        imu_acc_x = _to_i16(bytes_list[8], bytes_list[9]) * 19.6 / (2 ** 15)
        imu_acc_y = _to_i16(bytes_list[10], bytes_list[11]) * 19.6 / (2 ** 15)
        imu_acc_z = _to_i16(bytes_list[12], bytes_list[13]) * 19.6 / (2 ** 15)
        gyro_x = _to_i16(bytes_list[14], bytes_list[15]) * 500 / (2 ** 15)
        gyro_y = _to_i16(bytes_list[16], bytes_list[17]) * 500 / (2 ** 15)
        battery_voltage = int(bytes_list[20] + bytes_list[21], 16) * 0.001
        return speed_x, speed_y, imu_acc_x, imu_acc_y, imu_acc_z, gyro_x, gyro_y, speed_z, battery_voltage
    return None


# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv
def update_ugv_robot_state():
    global ugv_robot_data
    if cfg.sensor_mode == "simu":
        ugv_robot_data = build_simulated_robot_data()
        return
    try:
        ser = Serial(cfg.ugv_robot_port, 115200, timeout=0.05)
        line = ser.readline()
        ser.close()
        stm32_output = line.hex()[:48]
        stm32_result = parse_data(stm32_output)
        if stm32_result:
            cell_voltage = stm32_result[8]
            cell_percent = int(((cell_voltage - 20) / (23.5 - 20)) * 99 + 1)
            cell_percent = max(0, min(100, cell_percent))
            ugv_robot_data = {
                'battery_percent': f"{cell_percent}%", 'battery_raw': cell_percent,
                'speed_x': f"{stm32_result[0]:.2f} km/h", 'speed_y': f"{stm32_result[1]:.2f} km/h",
                'speed_z': f"{stm32_result[7]:.2f} °/s", 'acc_x': f"{stm32_result[2]:.2f} m/s²",
                'acc_y': f"{stm32_result[3]:.2f} m/s²", 'acc_z': f"{stm32_result[4]:.2f} m/s²",
                'gyro_x': f"{stm32_result[5]:.2f} °/s", 'gyro_y': f"{stm32_result[6]:.2f} °/s",
                'gyro_z': f"{stm32_result[7]:.2f} °/s"}
    except:
        pass


def get_ugv_robot_state():
    return ugv_robot_data


def send_serial_ugv(msg):
    if cfg.sensor_mode == "simu":
        return {"status": "success", "message": "模拟模式：命令已接收"}
    try:
        data = bytes.fromhex(msg.replace(" ", ""))
        ser = Serial(cfg.ugv_robot_port, 115200, timeout=0.05)
        ser.write(data)
        ser.close()
        return {"status": "success", "message": "命令发送成功"}
    except Exception as e:
        error_msg = f"小车未连接或串口编号设置错误，请前往系统设置修改，错误详情：{e}"
        print(error_msg)
        return {"status": "error", "message": error_msg}


def turn_left_ugv(gear):
    err = _handbrake_error()
    if err:
        return err
    if cfg.sensor_mode == "simu":
        update_simulated_speed(0.0)
        return {"status": "success", "message": "模拟模式：左转"}
    gear_hex_map = {6: "7B 00 00 00 00 00 00 01 2C 56 7D", 5: "7B 00 00 00 00 00 00 00 FA 81 7D",
                    4: "7B 00 00 00 00 00 00 00 C8 B3 7D", 3: "7B 00 00 00 00 00 00 00 96 ED 7D",
                    2: "7B 00 00 00 00 00 00 00 64 1F 7D", 1: "7B 00 00 00 00 00 00 00 32 49 7D"}
    hex_data = gear_hex_map.get(gear, "Gear Error")
    if hex_data == "Gear Error":
        return {"status": "error", "message": "无效的旋转挡位"}
    result = send_serial_ugv(hex_data)
    if result["status"] == "success":
        result["message"] = "小车逆时针旋转"
    return result


def turn_right_ugv(gear):
    err = _handbrake_error()
    if err:
        return err
    if cfg.sensor_mode == "simu":
        update_simulated_speed(0.0)
        return {"status": "success", "message": "模拟模式：右转"}
    gear_hex_map = {6: "7B 00 00 00 00 00 00 FE D4 51 7D", 5: "7B 00 00 00 00 00 00 FF 06 82 7D",
                    4: "7B 00 00 00 00 00 00 FF 38 BC 7D", 3: "7B 00 00 00 00 00 00 FF 6A EE 7D",
                    2: "7B 00 00 00 00 00 00 FF 9C 18 7D", 1: "7B 00 00 00 00 00 00 FF CE 4A 7D"}
    hex_data = gear_hex_map.get(gear, "Gear Error")
    if hex_data == "Gear Error":
        return {"status": "error", "message": "无效的旋转挡位"}
    result = send_serial_ugv(hex_data)
    if result["status"] == "success":
        result["message"] = "小车顺时针旋转"
    return result


def up_robot_ugv(gear):
    err = _handbrake_error()
    if err:
        return err
    if cfg.sensor_mode == "simu":
        target_speed_ms = 120.0 / 3.6
        update_simulated_speed(target_speed_ms)
        return {"status": "success", "message": f"模拟模式：前进，目标速度 120 km/h，正在加速"}
    gear_hex_map = {6: "7B 00 00 01 2C 00 00 00 00 56 7D", 5: "7B 00 00 00 FA 00 00 00 00 81 7D",
                    4: "7B 00 00 00 C8 00 00 00 00 B3 7D", 3: "7B 00 00 00 96 00 00 00 00 ED 7D",
                    2: "7B 00 00 00 64 00 00 00 00 1F 7D", 1: "7B 00 00 00 32 00 00 00 00 49 7D"}
    hex_data = gear_hex_map.get(gear, "Gear Error")
    if hex_data == "Gear Error":
        return {"status": "error", "message": "无效的移动挡位"}
    result = send_serial_ugv(hex_data)
    if result["status"] == "success":
        result["message"] = "小车前进"
    return result


def down_robot_ugv(gear):
    err = _handbrake_error()
    if err:
        return err
    if cfg.sensor_mode == "simu":
        target_speed = funct.get_speed_by_gear(gear, direction=-1)
        update_simulated_speed(target_speed)
        current_speed_kmh = abs(simulated_speed_x * 3.6)
        if current_speed_kmh > 0.1:
            return {"status": "success",
                    "message": f"模拟模式：正在减速停车，准备后退 (当前速度 {current_speed_kmh:.2f} km/h)"}
        else:
            return {"status": "success", "message": f"模拟模式：后退，速度 {abs(target_speed) * 3.6:.2f} km/h"}
    gear_hex_map = {6: "7B 00 00 FE D4 00 00 00 00 51 7D", 5: "7B 00 00 FF 06 00 00 00 00 82 7D",
                    4: "7B 00 00 FF 38 00 00 00 00 BC 7D", 3: "7B 00 00 FF 6A 00 00 00 00 EE 7D",
                    2: "7B 00 00 FF 9C 00 00 00 00 18 7D", 1: "7B 00 00 FF CE 00 00 00 00 4A 7D"}
    hex_data = gear_hex_map.get(gear, "Gear Error")
    if hex_data == "Gear Error":
        return {"status": "error", "message": "无效的移动挡位"}
    result = send_serial_ugv(hex_data)
    if result["status"] == "success":
        result["message"] = "小车后退"
    return result


def emergency_stop_ugv():
    if cfg.sensor_mode == "simu":
        global pending_reverse_target, is_stopping_for_reverse
        update_simulated_speed(0.0)
        pending_reverse_target = None
        is_stopping_for_reverse = False
        return {"status": "success", "message": "模拟模式：停车，速度已归零"}
    result = send_serial_ugv('7B 00 00 00 00 00 00 00 00 7B 7D')
    if result["status"] == "success":
        result["message"] = "小车停止成功"
    return result


def pull_handbrake():
    global handbrake_state
    handbrake_state = True
    if cfg.sensor_mode != "simu":
        send_serial_ugv('7B 00 00 00 00 00 00 00 00 7B 7D')
    else:
        update_simulated_speed(0.0)
    return {"status": "success", "message": "手刹已拉起（P档）"}


def release_handbrake():
    global handbrake_state
    handbrake_state = False
    return {"status": "success", "message": "手刹已释放（N档）"}


def get_handbrake_state():
    return handbrake_state
