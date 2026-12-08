import json
import os
import re
from collections import defaultdict


class GarbageClassifier:
    def __init__(self, rules_file='rules.json'):
        """初始化垃圾分类器"""
        self.rules_file = rules_file
        self.rules = self.load_rules()
        self.stats = defaultdict(int)

        # 构建快速查找字典
        self.keyword_to_category = {}
        self._build_keyword_dict()

    def load_rules(self):
        """加载垃圾分类规则"""
        try:
            if os.path.exists(self.rules_file):
                with open(self.rules_file, 'r', encoding='utf-8') as f:
                    rules = json.load(f)
                print(f"规则库已加载，共 {sum(len(items) for items in rules.values())} 条规则")
                return rules
            else:
                # 创建默认规则
                default_rules = {
                    "可回收物": ["塑料瓶", "瓶子", "纸箱", "报纸", "玻璃瓶", "易拉罐"],
                    "有害垃圾": ["电池", "灯泡", "药品", "化妆品"],
                    "厨余垃圾": ["苹果", "香蕉", "饭菜", "骨头"],
                    "其他垃圾": ["塑料袋", "纸巾", "陶瓷", "烟蒂"]
                }

                # 保存默认规则
                with open(self.rules_file, 'w', encoding='utf-8') as f:
                    json.dump(default_rules, f, ensure_ascii=False, indent=2)

                print(f"创建了默认规则库，共 {sum(len(items) for items in default_rules.values())} 条规则")
                return default_rules

        except Exception as e:
            print(f"加载规则库失败: {e}")
            return {}

    def _build_keyword_dict(self):
        """构建关键词到分类的映射字典"""
        self.keyword_to_category.clear()

        for category, keywords in self.rules.items():
            for keyword in keywords:
                self.keyword_to_category[keyword] = category

    def classify(self, item_name, confidence=0.0):
        """
        对物品进行分类

        参数:
            item_name: 物品名称
            confidence: 置信度（0.0-1.0）

        返回:
            (category, score) 分类和匹配得分
        """
        if not item_name or not item_name.strip():
            return ("未知", 0.0)

        item_name = item_name.strip()

        # 方法1: 精确匹配
        if item_name in self.keyword_to_category:
            self.stats[self.keyword_to_category[item_name]] += 1
            return (self.keyword_to_category[item_name], 1.0)

        # 方法2: 部分匹配（包含关系）
        best_match = None
        best_score = 0.0

        for keyword, category in self.keyword_to_category.items():
            if keyword in item_name:
                # 计算匹配得分：关键词长度 / 物品名称长度
                score = len(keyword) / len(item_name)
                if score > best_score:
                    best_score = score
                    best_match = category

        if best_match and best_score >= 0.5:  # 至少50%匹配
            self.stats[best_match] += 1
            return (best_match, best_score)

        # 方法3: 关键词提取和智能匹配
        category = self._intelligent_classify(item_name)

        if category != "未知":
            self.stats[category] += 1
            return (category, 0.3)  # 较低置信度

        # 方法4: 基于置信度的默认分类
        if confidence >= 0.8:
            return ("可回收物", 0.1)
        else:
            return ("未知", 0.0)

    def _intelligent_classify(self, item_name):
        """智能分类（基于关键词特征）"""
        item_lower = item_name.lower()

        # 可回收物特征词
        recyclable_keywords = ['塑料', '纸', '玻璃', '金属', '瓶', '罐', '盒',
                               '铁', '铝', '铜', '钢', '布', '衣', '书', '包']
        if any(keyword in item_lower for keyword in recyclable_keywords):
            return "可回收物"

        # 有害垃圾特征词
        hazardous_keywords = ['电池', '电瓶', '灯', '管', '药', '品', '油漆',
                              '化学', '汞', '镉', '铅', '酸', '碱', '毒', '害']
        if any(keyword in item_lower for keyword in hazardous_keywords):
            return "有害垃圾"

        # 厨余垃圾特征词
        kitchen_keywords = ['果', '菜', '饭', '肉', '鱼', '蛋', '茶', '骨',
                            '面包', '蛋糕', '饼干', '剩', '食', '吃', '饮']
        if any(keyword in item_lower for keyword in kitchen_keywords):
            return "厨余垃圾"

        # 其他垃圾特征词
        other_keywords = ['塑料', '袋', '纸巾', '陶瓷', '烟', '土', '尿',
                          '卫生', '纸', '壳', '皮', '发', '泥', '砂']
        if any(keyword in item_lower for keyword in other_keywords):
            return "其他垃圾"

        return "未知"

    def add_rule(self, keyword, category):
        """添加新规则"""
        if category not in self.rules:
            self.rules[category] = []

        if keyword not in self.rules[category]:
            self.rules[category].append(keyword)
            self.keyword_to_category[keyword] = category
            self._save_rules()
            print(f"已添加规则: {keyword} -> {category}")
            return True

        return False

    def remove_rule(self, keyword):
        """删除规则"""
        for category, keywords in self.rules.items():
            if keyword in keywords:
                keywords.remove(keyword)
                if keyword in self.keyword_to_category:
                    del self.keyword_to_category[keyword]
                self._save_rules()
                print(f"已删除规则: {keyword}")
                return True

        return False

    def _save_rules(self):
        """保存规则到文件"""
        try:
            with open(self.rules_file, 'w', encoding='utf-8') as f:
                json.dump(self.rules, f, ensure_ascii=False, indent=2, sort_keys=True)
            return True
        except Exception as e:
            print(f"保存规则失败: {e}")
            return False

    def export_rules(self, filename):
        """导出规则到文件"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.rules, f, ensure_ascii=False, indent=2)
            print(f"规则已导出到: {filename}")
            return True
        except Exception as e:
            print(f"导出规则失败: {e}")
            return False

    def import_rules(self, filename):
        """从文件导入规则"""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                new_rules = json.load(f)

            # 合并规则
            for category, keywords in new_rules.items():
                if category not in self.rules:
                    self.rules[category] = []

                for keyword in keywords:
                    if keyword not in self.rules[category]:
                        self.rules[category].append(keyword)

            # 重新构建字典并保存
            self._build_keyword_dict()
            self._save_rules()

            print(f"规则已从 {filename} 导入")
            return True

        except Exception as e:
            print(f"导入规则失败: {e}")
            return False

    def get_statistics(self):
        """获取分类统计"""
        total = sum(self.stats.values())

        if total == 0:
            return {
                'total': 0,
                'categories': {},
                'percentages': {}
            }

        percentages = {}
        for category, count in self.stats.items():
            percentages[category] = (count / total) * 100

        return {
            'total': total,
            'categories': dict(self.stats),
            'percentages': percentages
        }

    def reset_statistics(self):
        """重置统计"""
        self.stats.clear()
        print("分类统计已重置")

    def search_rules(self, query):
        """搜索规则"""
        results = {}

        for category, keywords in self.rules.items():
            matched_keywords = []

            for keyword in keywords:
                if query.lower() in keyword.lower():
                    matched_keywords.append(keyword)

            if matched_keywords:
                results[category] = matched_keywords

        return results