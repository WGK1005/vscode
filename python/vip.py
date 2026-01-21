# VIP电影播放器 - 修复版
import requests
import re
import tkinter as tk
import webbrowser
from tkinter import messagebox
import time

class VIPPlayer:
    def __init__(self):
        self.draw_board = tk.Tk()
        self.draw_board.title("VIP电影播放器")
        self.draw_board.geometry("500x400")
        
        # 备用解析接口列表（如果主网站无法访问）
        self.backup_urls = [
            "https://jx.bozrc.com:4433/player/?url=",
            "https://www.m3u8play.com/?play=",
            "https://jx.m3u8.tv/jiexi/?url=",
            "https://jx.parwix.com:4433/player/?url=",
            "https://jx.yparse.com/index.php?url="
        ]
        
        # 获取解析接口
        self.parser_urls = self.get_parser_urls()
        
        # 创建界面
        self.create_widgets()
        
    def get_parser_urls(self):
        """获取解析接口"""
        try:
            # 尝试多个可能的网站
            urls = []
            
            # 网站列表，尝试多个来源
            websites = [
    "http://www.qmaile.com/",           # 主要网站
    "https://www.qmaile.com/",          # HTTPS版本
    "http://jx.jiubojx.com/",           # 备用1
    "http://www.playm3u8.cn/",          # 备用2
    "http://jx.xmflv.com/",             # 备用3
    "https://okjx.cc/",                 # 备用4
]
            
            for url in websites:
                try:
                    print(f"正在尝试连接: {url}")
                    headers = {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                    }
                    # 设置超时时间
                    r = requests.get(url, headers=headers, timeout=10, verify=False)
                    
                    if r.status_code == 200:
                        r.encoding = r.apparent_encoding
                        url_content = r.text
                        
                        # 数据提取 - 尝试多种匹配模式
                        patterns = [
                            r'<option value="(.*?)" selected',
                            r'value="(http[^"]*?)".*?解析',
                            r'<input.*?value="(http[^"]*?)".*?接口'
                        ]
                        
                        for pattern in patterns:
                            code_re = re.compile(pattern)
                            found_urls = re.findall(code_re, url_content)
                            if found_urls:
                                urls.extend(found_urls)
                                print(f"从 {url} 找到了 {len(found_urls)} 个接口")
                                break
                        
                        # 如果找到了接口就停止尝试
                        if urls:
                            break
                            
                except Exception as e:
                    print(f"连接 {url} 失败: {e}")
                    continue
            
            # 如果从网站获取失败，使用备用接口
            if not urls:
                print("无法从网站获取接口，使用备用接口")
                urls = self.backup_urls
            
            # 去重并返回前5个
            unique_urls = []
            for url in urls:
                if url not in unique_urls:
                    unique_urls.append(url)
            
            return unique_urls[:5]
            
        except Exception as e:
            print(f"获取接口时发生错误: {e}")
            # 返回备用接口
            return self.backup_urls[:5]
    
    def create_widgets(self):
        """创建界面组件"""
        # 标题
        title_label = tk.Label(
            self.draw_board, 
            text="VIP电影播放器", 
            font=("微软雅黑", 16, "bold"),
            fg="blue"
        )
        title_label.pack(pady=10)
        
        # 解析接口选择框架
        interface_frame = tk.LabelFrame(self.draw_board, text="选择解析接口", font=("Arial", 10))
        interface_frame.pack(padx=20, pady=10, fill="x")
        
        self.bt = tk.StringVar()
        # 默认选择第一个接口
        if self.parser_urls:
            self.bt.set(self.parser_urls[0])
        
        # 创建单选按钮
        for i, url in enumerate(self.parser_urls):
            # 截取显示名称
            display_name = url[:30] + "..." if len(url) > 30 else url
            
            rb = tk.Radiobutton(
                interface_frame,
                text=f"接口{i+1}: {display_name}",
                variable=self.bt,
                value=url,
                font=("Arial", 9),
                anchor="w",
                width=50
            )
            rb.pack(anchor="w", padx=20, pady=2)
        
        # 播放链接输入框架
        input_frame = tk.LabelFrame(self.draw_board, text="输入视频链接", font=("Arial", 10))
        input_frame.pack(padx=20, pady=10, fill="x")
        
        # 输入框和标签
        tk.Label(
            input_frame, 
            text="视频链接:", 
            font=("Arial", 10)
        ).pack(anchor="w", padx=20, pady=5)
        
        self.tp1 = tk.Entry(input_frame, width=60, font=("Arial", 10))
        self.tp1.pack(padx=20, pady=5)
        
        # 示例标签
        example_label = tk.Label(
            input_frame,
            text="示例: https://v.qq.com/x/cover/xxx.html 或 https://www.iqiyi.com/v_xxx.html",
            font=("Arial", 8),
            fg="gray"
        )
        example_label.pack(anchor="w", padx=20, pady=(0, 10))
        
        # 按钮框架
        button_frame = tk.Frame(self.draw_board)
        button_frame.pack(pady=20)
        
        # 播放按钮
        play_btn = tk.Button(
            button_frame,
            text="播放视频",
            font=("Arial", 11, "bold"),
            width=12,
            height=2,
            bg="green",
            fg="white",
            command=self.open_browser
        )
        play_btn.pack(side="left", padx=10)
        
        # 清除按钮
        clear_btn = tk.Button(
            button_frame,
            text="清除链接",
            font=("Arial", 11),
            width=12,
            height=2,
            command=self.del_text
        )
        clear_btn.pack(side="left", padx=10)
        
        # 测试按钮
        test_btn = tk.Button(
            button_frame,
            text="测试接口",
            font=("Arial", 11),
            width=12,
            height=2,
            command=self.test_interface
        )
        test_btn.pack(side="left", padx=10)
        
        # 状态栏
        self.status_label = tk.Label(
            self.draw_board,
            text=f"已加载 {len(self.parser_urls)} 个解析接口",
            font=("Arial", 9),
            fg="green"
        )
        self.status_label.pack(pady=5)
        
        # 绑定回车键到播放功能
        self.draw_board.bind('<Return>', lambda event: self.open_browser())
    
    def open_browser(self):
        """打开浏览器播放"""
        selected_url = self.bt.get()
        video_url = self.tp1.get().strip()
        
        if not selected_url:
            messagebox.showerror("错误", "请选择一个解析接口！")
            return
            
        if not video_url:
            messagebox.showerror("错误", "请输入视频链接！")
            return
        
        # 验证链接格式
        if not video_url.startswith(('http://', 'https://')):
            messagebox.showerror("错误", "请输入有效的HTTP或HTTPS链接！")
            return
        
        # 拼接完整URL
        full_url = selected_url + video_url
        
        # 更新状态
        self.status_label.config(text="正在打开浏览器...", fg="blue")
        self.draw_board.update()
        
        try:
            print(f"正在打开: {full_url}")
            webbrowser.open(full_url)
            self.status_label.config(text="已打开浏览器，正在加载视频...", fg="green")
            
            # 3秒后恢复状态
            self.draw_board.after(3000, lambda: self.status_label.config(
                text=f"已加载 {len(self.parser_urls)} 个解析接口", 
                fg="green"
            ))
            
        except Exception as e:
            messagebox.showerror("错误", f"无法打开浏览器: {e}")
            self.status_label.config(text="打开失败", fg="red")
    
    def test_interface(self):
        """测试接口是否可用"""
        selected_url = self.bt.get()
        if not selected_url:
            messagebox.showwarning("提示", "请先选择一个接口进行测试")
            return
        
        self.status_label.config(text="正在测试接口连接...", fg="blue")
        self.draw_board.update()
        
        try:
            # 测试连接（只测试基础URL，不带视频参数）
            base_url = selected_url.split('?url=')[0] if '?url=' in selected_url else selected_url
            response = requests.get(base_url, timeout=5)
            
            if response.status_code == 200:
                messagebox.showinfo("测试结果", f"接口连接成功！\n状态码: {response.status_code}")
                self.status_label.config(text="接口测试成功 ✓", fg="green")
            else:
                messagebox.showwarning("测试结果", f"接口可能有问题\n状态码: {response.status_code}")
                self.status_label.config(text="接口测试警告 ⚠", fg="orange")
                
        except Exception as e:
            messagebox.showerror("测试结果", f"接口连接失败: {e}")
            self.status_label.config(text="接口测试失败 ✗", fg="red")
        
        # 5秒后恢复状态
        self.draw_board.after(5000, lambda: self.status_label.config(
            text=f"已加载 {len(self.parser_urls)} 个解析接口", 
            fg="green"
        ))
    
    def del_text(self):
        """清除输入框"""
        self.tp1.delete(0, "end")
        self.status_label.config(text="链接已清除", fg="gray")
        self.draw_board.after(2000, lambda: self.status_label.config(
            text=f"已加载 {len(self.parser_urls)} 个解析接口", 
            fg="green"
        ))
    
    def run(self):
        """运行程序"""
        self.draw_board.mainloop()

# 忽略SSL警告
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

if __name__ == "__main__":
    print("VIP电影播放器启动中...")
    print("正在获取解析接口...")
    
    app = VIPPlayer()
    app.run()