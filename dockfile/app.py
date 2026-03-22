#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
翻转校园跑 - Web管理系统
支持多用户Token管理和跑步状态管理
"""

from flask import Flask, render_template, request, jsonify
import requests
import urllib3
import json
from datetime import datetime
import os
import threading
import time

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'campus-run-secret-key-2024'

USER_TOKENS_FILE = 'data/user_tokens.json'

def ensure_data_dir():
    """确保数据目录存在"""
    data_dir = os.path.dirname(USER_TOKENS_FILE)
    if data_dir and not os.path.exists(data_dir):
        os.makedirs(data_dir)

def load_user_tokens():
    """加载用户Token数据"""
    ensure_data_dir()
    if os.path.exists(USER_TOKENS_FILE):
        with open(USER_TOKENS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_user_tokens(tokens):
    """保存用户Token数据"""
    ensure_data_dir()
    with open(USER_TOKENS_FILE, 'w', encoding='utf-8') as f:
        json.dump(tokens, f, ensure_ascii=False, indent=2)

class CampusRunAPI:
    """校园跑API客户端"""
    
    def __init__(self, token: str):
        self.token = token
        self.base_url = "https://mp.schoopia.com"
        self.session = requests.Session()
        self.session.verify = False
        
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Content-Type': 'application/json',
            'token': token,
        }
    
    def request(self, method: str, path: str, data: dict = None, params_in_url: bool = False):
        """统一请求方法"""
        url = f"{self.base_url}{path}"
        try:
            if method.upper() == 'GET':
                r = self.session.get(url, headers=self.headers, params=data, timeout=10)
            elif params_in_url:
                r = self.session.post(url, headers=self.headers, params=data, timeout=10)
            else:
                r = self.session.post(url, headers=self.headers, json=data, timeout=10)
            
            print(f"请求URL: {url}")
            print(f"响应状态码: {r.status_code}")
            print(f"响应内容: {r.text[:200]}")
            
            if not r.text.strip():
                return {'success': False, 'message': '服务器返回空响应', 'code': -1}
            
            return r.json()
        except json.JSONDecodeError as e:
            print(f"JSON解析错误: {e}")
            print(f"响应内容: {r.text}")
            return {'success': False, 'message': f'JSON解析失败: {str(e)}', 'code': -1}
        except Exception as e:
            print(f"请求异常: {e}")
            return {'success': False, 'message': str(e), 'code': -1}
    
    def login(self):
        """登录验证"""
        return self.request('POST', '/adm/sport/applet/user/automatic/login')
    
    def get_user_info(self):
        """获取用户信息"""
        return self.request('POST', '/adm/sport/applet/get/user/info')
    
    def get_run_config(self):
        """获取跑步配置"""
        return self.request('POST', '/adm/sport/applet/get/running/task/progress/info/by/userId')
    
    def get_school_areas(self):
        """获取学校区域"""
        return self.request('POST', '/adm/sport/applet/get/school/area/list')
    
    def get_running_record_info(self, record_code: str):
        """获取跑步记录信息"""
        params = {'record': record_code}
        return self.request('GET', '/adm/sport/applet/get/running/record/info/by/record', params)
    
    def get_now_running_info(self, run_type: int = 1):
        """获取当前跑步信息"""
        params = {'type': run_type}
        return self.request('GET', '/adm/sport/applet/get/now/running/info', params)
    
    def start_running(self, latitude: float, longitude: float):
        """开始跑步"""
        import time
        current_time = int(time.time())
        params = {
            'time': current_time,
            'latitude': latitude,
            'longitude': longitude,
            'lastLatitude': latitude,
            'lastLongitude': longitude,
            'type': 1
        }
        return self.request('POST', '/adm/sport/applet/start/running', params, params_in_url=True)
    
    def save_running_track(self, record_code: str, latitude: float, longitude: float, 
                          last_latitude: float, last_longitude: float, track_index: int = 1,
                          start_time: int = None, last_time: int = None):
        """保存跑步轨迹"""
        import time
        current_time = int(time.time())
        if start_time is None:
            start_time = current_time - 5
        if last_time is None:
            last_time = current_time - 5
        
        params = {
            'recordCode': record_code,
            'latitude': latitude,
            'longitude': longitude,
            'lastLatitude': last_latitude,
            'lastLongitude': last_longitude,
            'time': current_time,
            'startTime': start_time,
            'lastTime': last_time,
            'status': 0,
            'trackIndex': track_index,
            'type': 1
        }
        return self.request('POST', '/adm/sport/applet/save/running/track', params, params_in_url=True)
    
    def finish_running(self, record_code: str, latitude: float, longitude: float,
                      last_latitude: float = None, last_longitude: float = None,
                      start_time: int = None, last_time: int = None):
        """结束跑步"""
        import time
        current_time = int(time.time())
        if start_time is None:
            start_time = current_time - 600
        if last_time is None:
            last_time = current_time - 5
        if last_latitude is None:
            last_latitude = latitude
        if last_longitude is None:
            last_longitude = longitude
        
        params = {
            'recordCode': record_code,
            'latitude': latitude,
            'longitude': longitude,
            'lastLatitude': last_latitude,
            'lastLongitude': last_longitude,
            'time': current_time,
            'startTime': start_time,
            'lastTime': last_time,
            'type': 1
        }
        return self.request('POST', '/adm/sport/applet/finish/running', params, params_in_url=True)

@app.route('/')
def index():
    tokens = load_user_tokens()
    return render_template('index.html', tokens=tokens)

@app.route('/api/tokens', methods=['GET'])
def api_get_tokens():
    """获取所有用户Token"""
    tokens = load_user_tokens()
    return jsonify({'success': True, 'data': tokens})

@app.route('/api/tokens', methods=['POST'])
def api_add_token():
    """添加新用户Token"""
    data = request.json
    name = data.get('name', '').strip()
    token = data.get('token', '').strip()
    note = data.get('note', '').strip()
    
    if not name or not token:
        return jsonify({'success': False, 'message': '用户名和Token不能为空'})
    
    tokens = load_user_tokens()
    
    if token in [t['token'] for t in tokens.values()]:
        return jsonify({'success': False, 'message': '该Token已存在'})
    
    tokens[name] = {
        'token': token,
        'note': note,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'last_used': None,
        'run_count': 0,
        'last_run_date': None,
        'max_runs_per_day': 2,
        'auto_run': False,
        'running': False,
        'recordCode': None
    }
    
    save_user_tokens(tokens)
    return jsonify({'success': True, 'message': 'Token添加成功'})

@app.route('/api/tokens/<name>', methods=['DELETE'])
def api_delete_token(name):
    """删除用户Token"""
    tokens = load_user_tokens()
    
    if name not in tokens:
        return jsonify({'success': False, 'message': 'Token不存在'})
    
    del tokens[name]
    save_user_tokens(tokens)
    return jsonify({'success': True, 'message': 'Token删除成功'})

@app.route('/api/tokens/<name>/update', methods=['PUT'])
def api_update_token(name):
    """更新用户Token"""
    data = request.json
    new_token = data.get('token', '').strip()
    new_note = data.get('note', '').strip()
    
    if not new_token:
        return jsonify({'success': False, 'message': 'Token不能为空'})
    
    tokens = load_user_tokens()
    
    if name not in tokens:
        return jsonify({'success': False, 'message': 'Token不存在'})
    
    tokens[name]['token'] = new_token
    if new_note:
        tokens[name]['note'] = new_note
    tokens[name]['updated_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    save_user_tokens(tokens)
    return jsonify({'success': True, 'message': 'Token更新成功'})

@app.route('/api/user/info', methods=['POST'])
def api_user_info():
    """获取用户信息"""
    token = request.json.get('token', '')
    if not token:
        return jsonify({'success': False, 'message': 'Token不能为空'})
    
    api = CampusRunAPI(token)
    result = api.get_user_info()
    
    if result.get('success') or result.get('code') == 0:
        return jsonify(result)
    else:
        return jsonify({'success': False, 'message': result.get('message', result.get('desc', '获取失败'))})

@app.route('/api/run/config', methods=['POST'])
def api_run_config():
    """获取跑步配置"""
    token = request.json.get('token', '')
    if not token:
        return jsonify({'success': False, 'message': 'Token不能为空'})
    
    api = CampusRunAPI(token)
    result = api.get_run_config()
    
    if result.get('success') or result.get('code') == 0:
        return jsonify(result)
    else:
        return jsonify({'success': False, 'message': result.get('message', result.get('desc', '获取失败'))})

@app.route('/api/school/areas', methods=['POST'])
def api_school_areas():
    """获取学校区域"""
    token = request.json.get('token', '')
    if not token:
        return jsonify({'success': False, 'message': 'Token不能为空'})
    
    api = CampusRunAPI(token)
    result = api.get_school_areas()
    
    if result.get('success') or result.get('code') == 0:
        return jsonify(result)
    else:
        return jsonify({'success': False, 'message': result.get('message', result.get('desc', '获取失败'))})

@app.route('/api/run/start', methods=['POST'])
def api_run_start():
    """开始跑步"""
    # 检查时间限制
    current_time = datetime.now()
    current_hour = current_time.hour
    if not (7 <= current_hour < 21):
        return jsonify({'success': False, 'message': '当前时间不在打卡时间段内（7:00-21:00），无法开始跑步'})
    
    token = request.json.get('token', '')
    if not token:
        return jsonify({'success': False, 'message': 'Token不能为空'})
    
    # 检查总任务是否完成
    if check_total_task_completion(token):
        return jsonify({'success': False, 'message': '总任务已完成100公里，无需继续跑步'})
    
    # 检查跑步次数
    tokens = load_user_tokens()
    user_name = None
    for name, user_data in tokens.items():
        if user_data.get('token') == token:
            user_name = name
            break
    
    if user_name:
        user_data = tokens[user_name]
        last_run_date = user_data.get('last_run_date')
        run_count = user_data.get('run_count', 0)
        max_runs = user_data.get('max_runs_per_day', 2)
        today = datetime.now().strftime('%Y-%m-%d')
        
        # 检查是否是新的一天
        if last_run_date and last_run_date != today:
            # 新的一天，重置跑步次数
            run_count = 0
        
        # 检查跑步次数
        if run_count >= max_runs:
            return jsonify({'success': False, 'message': f'今日已完成{max_runs}次跑步，请明天继续'})
    
    api = CampusRunAPI(token)
    
    result = api.get_now_running_info()
    print(f"获取当前跑步状态: {result}")
    
    if result.get('success') or result.get('code') == 0:
        running_data = result.get('data', {})
        if running_data.get('runningFlag'):
            return jsonify({'success': False, 'message': '已经在跑步中'})
    
    result = api.get_user_info()
    print(f"获取用户信息: {result}")
    
    if not (result.get('success') or result.get('code') == 0):
        return jsonify({'success': False, 'message': '获取用户信息失败'})
    
    user_data = result.get('data', {})
    school_id = user_data.get('schoolId', 10001)
    
    result = api.get_school_areas()
    print(f"获取学校区域结果: {result}")
    
    if not (result.get('success') or result.get('code') == 0):
        return jsonify({'success': False, 'message': f'获取学校区域失败: {result.get("message", result.get("desc", "未知错误"))}'})
    
    areas = result.get('data', [])
    if not areas:
        return jsonify({'success': False, 'message': '没有学校区域数据'})
    
    area = areas[0]
    area_id = area.get('id', 10001)
    
    print(f"学校ID: {school_id}, 区域ID: {area_id}")
    
    latitude = 34.68736219618056
    longitude = 113.67205647786459
    
    print(f"开始跑步位置: 纬度={latitude}, 经度={longitude}")
    
    result = api.start_running(latitude, longitude)
    print(f"开始跑步结果: {result}")
    
    if result.get('success') or result.get('code') == 0:
        # 保存跑步状态
        data = result.get('data', {})
        running_info = data.get('runningInfo', {})
        record_code = running_info.get('code', '')
        
        tokens = load_user_tokens()
        user_name = None
        for name, user_data in tokens.items():
            if user_data.get('token') == token:
                user_name = name
                break
        
        if user_name:
            tokens[user_name]['running'] = True
            tokens[user_name]['recordCode'] = record_code
            save_user_tokens(tokens)
            print(f"保存用户跑步状态: {user_name}, recordCode: {record_code}")
        
        return jsonify(result)
    else:
        return jsonify({'success': False, 'message': result.get('message', result.get('desc', '开始跑步失败'))})

@app.route('/api/run/end', methods=['POST'])
def api_run_end():
    """结束跑步"""
    token = request.json.get('token', '')
    record_code = request.json.get('recordCode', '')
    
    if not token:
        return jsonify({'success': False, 'message': 'Token不能为空'})
    if not record_code:
        return jsonify({'success': False, 'message': '记录码不能为空'})
    
    api = CampusRunAPI(token)
    
    result = api.get_school_areas()
    if not (result.get('success') or result.get('code') == 0):
        return jsonify({'success': False, 'message': '获取学校区域失败'})
    
    areas = result.get('data', [])
    if not areas:
        return jsonify({'success': False, 'message': '没有学校区域数据'})
    
    end_area = areas[0]
    latitude = end_area.get('latitude', 0)
    longitude = end_area.get('longitude', 0)
    
    # 直接使用学校区域的坐标
    if latitude == 0 or longitude == 0:
        latitude = 34.68736219618056
        longitude = 113.67205647786459
    
    result = api.finish_running(record_code, latitude, longitude)
    
    if result.get('success') or result.get('code') == 0:
        # 强制清除跑步状态
        tokens = load_user_tokens()
        user_name = None
        for name, user_data in tokens.items():
            if user_data.get('token') == token:
                user_name = name
                break
        
        if user_name:
            user_data = tokens[user_name]
            today = datetime.now().strftime('%Y-%m-%d')
            
            # 检查是否是新的一天
            if user_data.get('last_run_date') != today:
                # 新的一天，重置跑步次数
                user_data['run_count'] = 1
            else:
                # 增加跑步次数
                user_data['run_count'] = user_data.get('run_count', 0) + 1
            
            user_data['last_run_date'] = today
            user_data['last_used'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # 强制清除跑步状态
            user_data['running'] = False
            user_data['recordCode'] = None
            
            save_user_tokens(tokens)
            print(f"更新用户跑步次数: {user_name}, 次数: {user_data['run_count']}")
            print(f"清除用户跑步状态: {user_name}")
        
        return jsonify(result)
    else:
        return jsonify({'success': False, 'message': result.get('message', result.get('desc', '结束跑步失败'))})

@app.route('/api/user/full-info', methods=['POST'])
def api_user_full_info():
    """获取用户完整信息（包含跑步状态）"""
    token = request.json.get('token', '')
    if not token:
        return jsonify({'success': False, 'message': 'Token不能为空'})
    
    api = CampusRunAPI(token)
    
    user_info = api.get_user_info()
    run_config = api.get_run_config()
    school_areas = api.get_school_areas()
    now_running = api.get_now_running_info()
    
    if (user_info.get('success') or user_info.get('code') == 0) and \
       (run_config.get('success') or run_config.get('code') == 0) and \
       (school_areas.get('success') or school_areas.get('code') == 0):
        
        return jsonify({
            'success': True,
            'data': {
                'user_info': user_info.get('data', {}),
                'run_config': run_config.get('data', {}),
                'school_areas': school_areas.get('data', []),
                'now_running': now_running.get('data', {}) if now_running.get('success') or now_running.get('code') == 0 else {}
            }
        })
    else:
        return jsonify({
            'success': False, 
            'message': '获取用户完整信息失败'
        })

@app.route('/api/user/auto-run', methods=['POST'])
def api_toggle_auto_run():
    """切换用户自动跑步状态"""
    name = request.json.get('name', '').strip()
    auto_run = request.json.get('auto_run', False)
    
    if not name:
        return jsonify({'success': False, 'message': '用户名不能为空'})
    
    tokens = load_user_tokens()
    
    if name not in tokens:
        return jsonify({'success': False, 'message': '用户不存在'})
    
    tokens[name]['auto_run'] = auto_run
    save_user_tokens(tokens)
    
    status = '已开启' if auto_run else '已关闭'
    return jsonify({'success': True, 'message': f'自动跑步{status}', 'auto_run': auto_run})

@app.route('/api/user/status', methods=['POST'])
def api_user_status():
    """获取用户实时跑步状态"""
    token = request.json.get('token', '')
    if not token:
        return jsonify({'success': False, 'message': 'Token不能为空'})
    
    api = CampusRunAPI(token)
    
    now_running = api.get_now_running_info()
    run_config = api.get_run_config()
    
    is_running = False
    current_distance = 0
    today_completed = 0
    total_distance = 0
    target_distance = 100000
    
    if now_running.get('success') or now_running.get('code') == 0:
        running_data = now_running.get('data', {})
        is_running = running_data.get('runningFlag', False)
        if is_running:
            current_distance = running_data.get('runningDistance', 0) or running_data.get('distance', 0)
    
    if run_config.get('success') or run_config.get('code') == 0:
        config_data = run_config.get('data', {})
        total_distance = config_data.get('validDistance', 0) or config_data.get('taskValidDistance', 0)
        today_completed = config_data.get('dayValidNumber', 0) or config_data.get('validNumber', 0)
    
    return jsonify({
        'success': True,
        'data': {
            'is_running': is_running,
            'current_distance': current_distance,
            'today_completed': today_completed,
            'total_distance': total_distance,
            'target_distance': target_distance
        }
    })

def check_total_task_completion(token):
    """检查用户总任务完成情况"""
    try:
        api = CampusRunAPI(token)
        run_config = api.get_run_config()
        if run_config.get('success') or run_config.get('code') == 0:
            data = run_config.get('data', {})
            total_distance = data.get('validDistance') or data.get('taskValidDistance') or 0
            if total_distance >= 100000:
                return True
        return False
    except Exception as e:
        print(f"检查总任务完成情况失败: {e}")
        return False

def auto_run_for_user(user_name, user_data, current_date):
    """为单个用户执行自动跑步（独立线程）"""
    try:
        token = user_data.get('token')
        
        if not user_data.get('auto_run', False):
            return
        
        if check_total_task_completion(token):
            print(f"[自动跑步] 用户 {user_name} 总任务已完成100公里，跳过")
            return
        
        last_run_date = user_data.get('last_run_date')
        run_count = user_data.get('run_count', 0)
        max_runs = user_data.get('max_runs_per_day', 2)
        
        if last_run_date and last_run_date != current_date:
            run_count = 0
        
        # 检查今日任务是否已完成，如果完成则结束任何进行中的跑步
        if run_count >= max_runs:
            print(f"[自动跑步] 用户 {user_name} 今日已完成{run_count}次跑步")
            # 检查是否有未完成的跑步，如果有则结束它
            api = CampusRunAPI(token)
            result = api.get_now_running_info()
            if result.get('success') or result.get('code') == 0:
                running_data = result.get('data', {})
                if running_data.get('runningFlag'):
                    record_code = running_data.get('code') or user_data.get('recordCode')
                    if record_code:
                        print(f"[自动跑步] 用户 {user_name} 今日任务已完成，自动结束进行中的跑步")
                        latitude = 34.68736219618056
                        longitude = 113.67205647786459
                        end_result = api.finish_running(record_code, latitude, longitude)
                        if end_result.get('success') or end_result.get('code') == 0:
                            tokens = load_user_tokens()
                            if user_name in tokens:
                                tokens[user_name]['running'] = False
                                tokens[user_name]['recordCode'] = None
                                save_user_tokens(tokens)
                            print(f"[自动跑步] 用户 {user_name} 跑步已自动结束")
            return
        
        api = CampusRunAPI(token)
        
        result = api.get_now_running_info()
        if result.get('success') or result.get('code') == 0:
            running_data = result.get('data', {})
            if running_data.get('runningFlag'):
                print(f"[自动跑步] 用户 {user_name} 已经在跑步中，跳过")
                return
        
        latitude = 34.68736219618056
        longitude = 113.67205647786459
        
        start_result = api.start_running(latitude, longitude)
        if start_result.get('success') or start_result.get('code') == 0:
            data = start_result.get('data', {})
            running_info = data.get('runningInfo', {})
            record_code = running_info.get('code', '')
            
            tokens = load_user_tokens()
            if user_name in tokens:
                tokens[user_name]['running'] = True
                tokens[user_name]['recordCode'] = record_code
                save_user_tokens(tokens)
            
            print(f"[自动跑步] 用户 {user_name} 跑步已自动开始")
        else:
            print(f"[自动跑步] 用户 {user_name} 跑步开始失败: {start_result.get('message', start_result.get('desc', '未知错误'))}")
            
    except Exception as e:
        print(f"[自动跑步] 用户 {user_name} 自动跑步失败: {e}")

def scheduled_run_task():
    """定时跑步任务 - 支持多用户独立API调用"""
    print("=" * 50)
    print("定时跑步任务已启动")
    print("时间限制: 早上7:00 - 晚上21:00")
    print("每日限制: 每个用户最多2次")
    print("总任务目标: 100公里")
    print("API调用: 用户之间独立并行")
    print("=" * 50)
    
    last_auto_run_minute = -1
    
    while True:
        try:
            current_time = datetime.now()
            current_hour = current_time.hour
            current_minute = current_time.minute
            current_date = current_time.strftime('%Y-%m-%d')
            
            is_checkin_time = 7 <= current_hour < 21
            
            if is_checkin_time:
                if current_minute % 30 == 0 and current_minute != last_auto_run_minute:
                    last_auto_run_minute = current_minute
                    print(f"\n[{current_time.strftime('%H:%M:%S')}] 检查自动跑步任务...")
                    
                    tokens = load_user_tokens()
                    
                    threads = []
                    for user_name, user_data in tokens.items():
                        if user_data.get('auto_run', False):
                            thread = threading.Thread(
                                target=auto_run_for_user,
                                args=(user_name, user_data, current_date)
                            )
                            thread.start()
                            threads.append(thread)
                    
                    for thread in threads:
                        thread.join()
                    
                    print(f"[{current_time.strftime('%H:%M:%S')}] 自动跑步检查完成")
            else:
                last_auto_run_minute = -1
                
                if current_minute == 0:
                    print(f"[{current_time.strftime('%H:%M:%S')}] 非打卡时间 (7:00-21:00)，自动跑步已暂停")
                
                tokens = load_user_tokens()
                for user_name, user_data in tokens.items():
                    if user_data.get('running') and user_data.get('recordCode'):
                        print(f"[非打卡时间] 自动停止用户 {user_name} 的跑步")
                        try:
                            api = CampusRunAPI(user_data.get('token'))
                            latitude = 34.68736219618056
                            longitude = 113.67205647786459
                            
                            result = api.finish_running(user_data.get('recordCode'), latitude, longitude)
                            if result.get('success') or result.get('code') == 0:
                                tokens[user_name]['running'] = False
                                tokens[user_name]['recordCode'] = None
                                save_user_tokens(tokens)
                                print(f"[非打卡时间] 用户 {user_name} 跑步已自动停止")
                        except Exception as e:
                            print(f"[非打卡时间] 用户 {user_name} 自动停止跑步失败: {e}")
            
            # 检查今日任务已完成的用户，结束他们进行中的跑步
            if current_minute % 10 == 0:
                tokens = load_user_tokens()
                for user_name, user_data in tokens.items():
                    last_run_date = user_data.get('last_run_date')
                    run_count = user_data.get('run_count', 0)
                    max_runs = user_data.get('max_runs_per_day', 2)
                    
                    if last_run_date == current_date and run_count >= max_runs:
                        # 今日任务已完成，检查是否有进行中的跑步
                        try:
                            api = CampusRunAPI(user_data.get('token'))
                            result = api.get_now_running_info()
                            if result.get('success') or result.get('code') == 0:
                                running_data = result.get('data', {})
                                if running_data.get('runningFlag'):
                                    record_code = running_data.get('code') or user_data.get('recordCode')
                                    if record_code:
                                        print(f"[任务完成检查] 用户 {user_name} 今日任务已完成，结束进行中的跑步")
                                        latitude = 34.68736219618056
                                        longitude = 113.67205647786459
                                        end_result = api.finish_running(record_code, latitude, longitude)
                                        if end_result.get('success') or end_result.get('code') == 0:
                                            tokens[user_name]['running'] = False
                                            tokens[user_name]['recordCode'] = None
                                            save_user_tokens(tokens)
                                            print(f"[任务完成检查] 用户 {user_name} 跑步已结束")
                        except Exception as e:
                            print(f"[任务完成检查] 用户 {user_name} 结束跑步失败: {e}")
            
            time.sleep(60)
        except Exception as e:
            print(f"定时任务异常: {e}")
            time.sleep(60)

if __name__ == '__main__':
    print("========================================")
    print("翻转校园跑 - Web管理系统")
    print("========================================")
    print()
    print("正在启动Web服务器...")
    print("请在浏览器中访问: http://localhost:5000")
    print("按Ctrl+C停止服务")
    print("========================================")
    print()
    
    # 启动定时任务线程
    scheduler_thread = threading.Thread(target=scheduled_run_task, daemon=True)
    scheduler_thread.start()
    print("定时跑步任务已启动，每天07:00自动开始跑步")
    print()
    
    try:
        # 使用环境变量 PORT（Railway 需要）
        port = int(os.environ.get('PORT', 5000))
        app.run(debug=False, host='0.0.0.0', port=port)
    except KeyboardInterrupt:
        print("\n服务已停止")
    except Exception as e:
        print(f"\n启动失败: {e}")