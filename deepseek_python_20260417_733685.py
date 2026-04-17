import requests
import json
import os
import logging

# 在阿里云函数计算中，日志会被自动收集，方便调试
logger = logging.getLogger()

def call_deepseek_api(api_key, user_query):
    """这是专门用来和DeepSeek聊天的大脑"""
    try:
        # 这是DeepSeek官方推荐的API地址，用来进行智能对话
        url = "https://api.deepseek.com/chat/completions"
        # 告诉DeepSeek我们是谁，使用什么格式的加密方式
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        # 告诉DeepSeek模型我们要问它什么问题，这里给DeepSeek设定了一个可爱的助手人设
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": "你是一个聪明、友善且乐于助人的智能语音助手，名叫小精灵。"},
                {"role": "user", "content": user_query}
            ]
        }
        # 发送请求给DeepSeek
        response = requests.post(url, headers=headers, json=payload, timeout=4)
        # 如果状态码是200，说明请求成功，从返回的数据中提取出DeepSeek的回答
        if response.status_code == 200:
            reply = response.json()["choices"][0]["message"]["content"]
            return reply
        else:
            # 如果请求失败，记录错误日志，并给出友好的提示
            logger.error(f"DeepSeek API调用失败: {response.status_code} - {response.text}")
            return "哎呀，我的大脑有点卡壳了，请稍后再试吧。"

    except requests.exceptions.Timeout:
        logger.error("调用DeepSeek API超时")
        return "网络有点慢，我还没想好，能再说一次吗？"
    except Exception as e:
        logger.error(f"调用DeepSeek API时发生未知错误: {e}")
        return "我好像遇到了一点技术问题，先让我休息一下。"

def handler(environ, start_response):
    """这是阿里云函数计算服务的入口函数，所有发给这个服务的请求都从这儿开始"""
    # 这里设置你的DeepSeek API Key，请务必将下面的字符串替换为你自己的真实Key！！！
    # 注意：线上部署时，更安全的做法是设置环境变量，这里为求简单，直接替换。
    api_key = "sk-37f682ad23584de9a4511f27f5311534"
    
    try:
        # 获取请求体的大小
        try:
            request_body_size = int(environ.get('CONTENT_LENGTH', 0))
        except (ValueError):
            request_body_size = 0

        # 读取请求体的原始数据
        request_body = environ['wsgi.input'].read(request_body_size)
        # 将原始的JSON字符串解析为Python字典
        event = json.loads(request_body.decode('utf-8'))
        logger.info(f"收到天猫精灵的请求: {event}")
        
        # 这是最关键的一步：从请求数据中提取用户说的话
        # 天猫精灵会把用户说的话放在 request_body 的 "intent" -> "slots" -> "query" 里
        user_input = event.get('intent', {}).get('slots', {}).get('query', {}).get('value', '')
        
        # 如果没有提取到用户说的话，可能是用户直接说了调用词，我们给它一个友好的回复
        if not user_input:
            reply_text = "你好呀，我是你的AI助手，有什么想问的尽管说！"
        else:
            # 如果提取到了用户说的话，就调用DeepSeek来获取智能回答
            reply_text = call_deepseek_api(api_key, user_input)
            
        # 按照天猫精灵要求的格式，包装好我们的回答，告诉天猫精灵播放这段文本
        response_body = {
            "returnCode": "0",
            "returnErrorSolution": "",
            "returnMessage": "",
            "returnValue": {
                "reply": reply_text,
                "resultType": "RESULT"
            }
        }
        
        # 构造HTTP响应，返回给天猫精灵
        status = '200 OK'
        response_headers = [('Content-type', 'application/json')]
        start_response(status, response_headers)
        return [json.dumps(response_body).encode('utf-8')]
        
    except Exception as e:
        # 如果代码发生任何意料之外的错误，记录日志并返回一个标准的错误回复
        logger.error(f"处理请求时发生错误: {e}")
        error_response = {
            "returnCode": "1",
            "returnErrorSolution": "服务器繁忙，请稍后再试",
            "returnMessage": f"Internal Server Error: {e}",
            "returnValue": {}
        }
        status = '500 Internal Server Error'
        response_headers = [('Content-type', 'application/json')]
        start_response(status, response_headers)
        return [json.dumps(error_response).encode('utf-8')]