import streamlit as st
import requests
import time
import pandas as pd

# 1. 页面基础设置
st.set_page_config(
    page_title="API 模型权限查询工具",
    page_icon="🔎",
    layout="centered"
)

# 2. 自定义 CSS
st.markdown("""
    <style>
    .stApp { font-family: 'Segoe UI', sans-serif; }
    .success-box { 
        padding: 15px; 
        background-color: #ecfdf5; 
        border: 1px solid #a7f3d0; 
        border-radius: 8px; 
        color: #065f46;
        margin-bottom: 10px;
    }
    </style>
""", unsafe_allow_html=True)

# 3. 核心逻辑：测试并获取模型列表
def test_and_get_models(provider, api_key):
    start_time = time.time()
    
    # 初始化返回数据
    result = {
        "success": False,
        "msg": "",
        "latency": 0,
        "model_list": [],     # 存放模型名称的列表
        "model_count": 0      # 模型数量
    }

    try:
        # --- OpenAI 逻辑 ---
        if provider == "openai":
            url = "https://api.openai.com/v1/models"
            headers = {"Authorization": f"Bearer {api_key}"}
            response = requests.get(url, headers=headers, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                # 提取 id 字段
                model_ids = [item["id"] for item in data.get("data", [])]
                model_ids.sort() # 排序
                
                result["success"] = True
                result["model_list"] = model_ids
                result["model_count"] = len(model_ids)
                result["msg"] = "连接成功"
            else:
                result["msg"] = f"错误: {response.status_code} - {response.text}"

        # --- Grok (xAI) 逻辑 ---
        elif provider == "grok":
            url = "https://api.x.ai/v1/models"
            headers = {"Authorization": f"Bearer {api_key}"}
            response = requests.get(url, headers=headers, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                model_ids = [item["id"] for item in data.get("data", [])]
                model_ids.sort()
                
                result["success"] = True
                result["model_list"] = model_ids
                result["model_count"] = len(model_ids)
                result["msg"] = "连接成功"
            else:
                result["msg"] = f"错误: {response.status_code} - {response.text}"

        # --- Gemini (Google) 逻辑 ---
        elif provider == "gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
            response = requests.get(url, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                # Gemini 返回的是 name: "models/gemini-pro"，我们需要去掉前缀
                model_ids = [item["name"].replace("models/", "") for item in data.get("models", [])]
                model_ids.sort()
                
                result["success"] = True
                result["model_list"] = model_ids
                result["model_count"] = len(model_ids)
                result["msg"] = "连接成功"
            else:
                result["msg"] = f"错误: {response.status_code} - {response.text}"

        # --- Claude (Anthropic) 逻辑 ---
        elif provider == "claude":
            # 注意：Anthropic 目前没有公开的 List Models 接口
            # 我们只能发一条消息验证 Key 是否有效
            url = "https://api.anthropic.com/v1/messages"
            headers = {
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            }
            data = {
                "model": "claude-3-haiku-20240307",
                "max_tokens": 1,
                "messages": [{"role": "user", "content": "hi"}]
            }
            response = requests.post(url, headers=headers, json=data, timeout=15)
            
            if response.status_code == 200:
                result["success"] = True
                # 因为无法获取列表，我们手动返回一个提示
                result["model_list"] = ["claude-3-opus", "claude-3-sonnet", "claude-3-haiku (及其他)"] 
                result["model_count"] = "N/A"
                result["msg"] = "Key 有效 (Claude API 不支持自动列出模型)"
            else:
                result["msg"] = f"错误: {response.status_code} - {response.text}"

    except Exception as e:
        result["msg"] = f"网络异常: {str(e)}"
    
    result["latency"] = round((time.time() - start_time) * 1000, 2)
    return result

# 4. 界面布局
st.title("🔎 API 可用模型检测器")
st.markdown("不仅检测 Key 是否有效，还能列出该 Key 有权限调用的所有模型名称。")

tabs = st.tabs(["OpenAI", "Claude", "Grok", "Gemini"])

# 定义 Tabs 内容
providers = {
    "OpenAI": "openai",
    "Claude": "claude",
    "Grok": "grok",
    "Gemini": "gemini"
}

for tab, (name, code) in zip(tabs, providers.items()):
    with tab:
        st.subheader(f"{name} 模型查询")
        
        col1, col2 = st.columns([3, 1])
        api_key = col1.text_input(f"输入 {name} Key", type="password", key=f"key_{code}")
        btn = col2.button(f"查询模型", key=f"btn_{code}", use_container_width=True)

        if btn:
            if not api_key:
                st.error("请输入 Key")
            else:
                with st.spinner(f"正在向 {name} 请求模型列表..."):
                    data = test_and_get_models(code, api_key)
                
                if data["success"]:
                    # 成功显示区
                    st.markdown(f"""
                        <div class="success-box">
                            <b>✅ 验证成功</b> | 耗时 {data['latency']}ms
                        </div>
                    """, unsafe_allow_html=True)

                    # 指标卡片
                    m_col1, m_col2 = st.columns(2)
                    m_col1.metric("状态", "Active", delta="200 OK")
                    
                    if code != "claude":
                        m_col2.metric("可用模型数量", data["model_count"], delta="Models")
                        
                        # 使用 DataFrame 展示列表，自带搜索和排序功能
                        st.markdown("### 📋 可用模型列表")
                        df = pd.DataFrame(data["model_list"], columns=["Model Name"])
                        st.dataframe(
                            df, 
                            use_container_width=True, 
                            height=300, 
                            hide_index=True
                        )
                    else:
                        m_col2.metric("可用模型数量", "未知", delta_color="off")
                        st.info("ℹ️ Claude 官方 API 暂不支持通过 Key 拉取模型列表，但您的 Key 已经验证可以使用。")
                        
                else:
                    st.error(f"❌ 验证失败: {data['msg']}")

st.divider()
st.caption("提示：OpenAI 和 Grok 的列表通常很长，包含了很多历史版本（如 gpt-4-0613 等）。您可以直接在表格上方点击搜索图标进行查找。")
