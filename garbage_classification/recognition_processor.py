import requests
import base64
import json
import time
import os
from datetime import datetime, timedelta
import configparser
from urllib.parse import urlencode


class RecognitionProcessor:
    def __init__(self, config_file='config.ini'):
        """初始化识别处理器"""
        self.config = configparser.ConfigParser()
        self.config.read(config_file, encoding='utf-8')

        # API配置
        self.api_key = self.config['API'].get('api_key', '')
        self.secret_key = self.config['API'].get('secret_key', '')
        self.token_url = self.config['API'].get('token_url', '')
        self.recognition_url = self.config['API'].get('recognition_url', '')

        # 系统配置
        self.max_daily_free = int(self.config['System'].get('max_daily_free', '500'))
        self.results_path = self.config['System'].get('results_path', './results')
        os.makedirs(self.results_path, exist_ok=True)

        # 使用统计
        self.usage_file = os.path.join(self.results_path, 'usage.json')
        self.today_usage = 0
        self.total_usage = 0
        self.today_date = datetime.now().strftime('%Y-%m-%d')

        # Token管理
        self.access_token = None
        self.token_expire_time = 0

        # 缓存管理
        self.cache = {}
        self.max_cache = int(self.config['System'].get('max_cache', '100'))

        # 加载使用统计
        self.load_usage()

        print(f"识别处理器初始化完成，今日已用: {self.today_usage}/{self.max_daily_free}")

    def load_usage(self):
        """加载使用统计"""
        try:
            if os.path.exists(self.usage_file):
                with open(self.usage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                    # 检查是否是今天的数据
                    if data.get('date') == self.today_date:
                        self.today_usage = data.get('today_usage', 0)
                        self.total_usage = data.get('total_usage', 0)
                    else:
                        # 新的一天，重置今日使用量
                        self.today_usage = 0
                        self.total_usage = data.get('total_usage', 0)
        except Exception as e:
            print(f"加载使用统计失败: {e}")
            self.today_usage = 0
            self.total_usage = 0

    def save_usage(self):
        """保存使用统计"""
        try:
            data = {
                'date': self.today_date,
                'today_usage': self.today_usage,
                'total_usage': self.total_usage,
                'last_update': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }

            with open(self.usage_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存使用统计失败: {e}")

    def get_access_token(self, force_refresh=False):
        """获取Access Token"""
        current_time = time.time()

        # 如果token有效且未过期，直接返回
        if not force_refresh and self.access_token and current_time < self.token_expire_time:
            return self.access_token

        try:
            params = {
                'grant_type': 'client_credentials',
                'client_id': self.api_key,
                'client_secret': self.secret_key
            }

            print("正在获取Access Token...")
            response = requests.post(self.token_url, params=params, timeout=10)
            response.raise_for_status()
            result = response.json()

            if 'access_token' in result:
                self.access_token = result['access_token']
                # Token有效期通常为30天，这里设置为29天安全期
                self.token_expire_time = current_time + (29 * 24 * 3600)
                print(f"Token获取成功: {self.access_token[:20]}...")
                return self.access_token
            else:
                error_msg = result.get('error_description', '未知错误')
                print(f"获取Token失败: {error_msg}")
                return None

        except requests.exceptions.Timeout:
            print("获取Token超时")
            return None
        except requests.exceptions.ConnectionError:
            print("网络连接错误")
            return None
        except Exception as e:
            print(f"获取Token时发生错误: {e}")
            return None

    def recognize_image(self, image_path, use_cache=True):
        """识别图片中的物体"""
        # 检查图片文件
        if not os.path.exists(image_path):
            return {"error": "图片文件不存在", "code": 1001}

        # 检查文件大小
        file_size = os.path.getsize(image_path)
        if file_size > 4 * 1024 * 1024:  # 4MB限制
            return {"error": f"图片文件过大 ({file_size / 1024 / 1024:.2f}MB > 4MB)", "code": 1002}

        # 检查免费额度
        if self.today_usage >= self.max_daily_free:
            return {"error": f"今日免费额度已用完 ({self.today_usage}/{self.max_daily_free})", "code": 1003}

        # 检查缓存
        if use_cache:
            file_hash = self._get_file_hash(image_path)
            if file_hash in self.cache:
                print("使用缓存结果")
                result = self.cache[file_hash].copy()
                result['cached'] = True
                return result

        # 获取Token
        token = self.get_access_token()
        if not token:
            return {"error": "无法获取Access Token", "code": 1004}

        try:
            # 读取并编码图片
            with open(image_path, 'rb') as f:
                image_data = base64.b64encode(f.read()).decode('utf-8')

            headers = {'Content-Type': 'application/x-www-form-urlencoded'}
            data = {
                'access_token': token,
                'image': image_data,
                'baike_num': 5,  # 获取百度百科信息
                'top_num': 10  # 返回前10个结果
            }

            print(f"正在识别图片: {os.path.basename(image_path)}")
            start_time = time.time()

            response = requests.post(self.recognition_url, headers=headers, data=data, timeout=30)
            response.raise_for_status()
            result = response.json()

            elapsed_time = time.time() - start_time
            print(f"识别完成，耗时: {elapsed_time:.2f}秒")

            # 更新使用统计
            self.today_usage += 1
            self.total_usage += 1
            self.save_usage()

            # 添加额外信息
            result['elapsed_time'] = elapsed_time
            result['timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            result['image_path'] = image_path
            result['today_usage'] = self.today_usage
            result['total_usage'] = self.total_usage
            result['cached'] = False

            # 缓存结果
            if use_cache:
                file_hash = self._get_file_hash(image_path)
                self.cache[file_hash] = result.copy()

                # 清理缓存，如果超过最大限制
                if len(self.cache) > self.max_cache:
                    oldest_key = next(iter(self.cache))
                    del self.cache[oldest_key]

            return result

        except requests.exceptions.Timeout:
            return {"error": "请求超时，请稍后重试", "code": 1005}
        except requests.exceptions.ConnectionError:
            return {"error": "网络连接错误，请检查网络", "code": 1006}
        except requests.exceptions.HTTPError as e:
            return {"error": f"HTTP错误: {e}", "code": 1007}
        except Exception as e:
            return {"error": f"识别过程中发生错误: {str(e)}", "code": 1008}

    def _get_file_hash(self, filepath):
        """获取文件哈希值（简化版）"""
        import hashlib
        try:
            with open(filepath, 'rb') as f:
                file_hash = hashlib.md5(f.read(8192)).hexdigest()
            return file_hash
        except:
            return str(os.path.getsize(filepath))

    def get_usage_statistics(self):
        """获取使用统计"""
        return {
            'today_date': self.today_date,
            'today_usage': self.today_usage,
            'max_daily_free': self.max_daily_free,
            'total_usage': self.total_usage,
            'remaining_today': self.max_daily_free - self.today_usage
        }

    def clear_cache(self):
        """清理缓存"""
        self.cache.clear()
        print("缓存已清理")

    def save_result_to_file(self, result, filename=None):
        """将识别结果保存到文件"""
        try:
            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"result_{timestamp}.json"

            if not os.path.isabs(filename):
                filename = os.path.join(self.results_path, filename)

            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2, default=str)

            print(f"结果已保存到: {filename}")
            return filename

        except Exception as e:
            print(f"保存结果失败: {e}")
            return None