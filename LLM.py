from zai import ZhipuAiClient

class zhipuCaller:
    def __init__(self):
        self.client = ZhipuAiClient(api_key="8b1ccc1ad2eb437b9dea6386d4e1d7ac.TaRddVCcYXxsV4T8")  # 请填写您自己的 API Key

    def get_ori_(self, prompt):
        response = self.client.chat.completions.create(
            model="glm-4.7-flash",
            messages=[
                {"role": "user", "content": "请分析这段代码,描述它实现了什么功能,要求尽可能简明扼要"+prompt},
            ],
            thinking={
                "type": "enabled",    # 启用深度思考模式
            },
            max_tokens=65536,          # 最大输出 tokens
            temperature=1.0           # 控制输出的随机性
        )
        # 获取完整回复
        print("="*50)
        print(response.choices[0].message.content)
        print("="*50)
        return response.choices[0].message.content
    
    def get_response(self, prompt):
        response = self.client.chat.completions.create(
            model="glm-4.7-flash",
            messages=[
                {"role": "user", "content": prompt},
            ],
            thinking={
                "type": "enabled",    # 启用深度思考模式
            },
            max_tokens=65536,          # 最大输出 tokens
            temperature=1.0           # 控制输出的随机性
        )
        # 获取完整回复
        print("="*50)
        print(response.choices[0].message.content)
        print("="*50)
        return response.choices[0].message.content