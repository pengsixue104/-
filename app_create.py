import streamlit as st
import docx
import re
import random
import json
import os

# --- 页面配置 ---
st.set_page_config(page_title="逻辑判断智能刷题V2", page_icon="🎓", layout="wide")

# --- 核心解析逻辑 ---
@st.cache_data
def parse_docx(q_file, a_file):
    # 题目解析
    q_doc = docx.Document(q_file)
    qs = {}
    curr_id = None
    for p in q_doc.paragraphs:
        text = p.text.strip()
        if not text: continue
        q_match = re.match(r'^(\d+)\s*[\.．\s]', text)
        if q_match:
            curr_id = q_match.group(1)
            qs[curr_id] = {"id": curr_id, "q": text, "opts": [], "ans": "", "note": ""}
        elif curr_id:
            opts = re.findall(r'([A-D][\.．].*?)(?=[A-D][\.．]|$)', text)
            if opts:
                qs[curr_id]["opts"].extend([o.strip() for o in opts])
            elif not any(x in text for x in ['练习题', '逻辑判断']):
                qs[curr_id]["q"] += "\n" + text

    # 答案解析
    a_doc = docx.Document(a_file)
    curr_id = None
    is_parsing_note = False
    for p in a_doc.paragraphs:
        text = p.text.strip()
        if not text: continue
        a_match = re.match(r'^(\d+)\s*[\.．\s]', text)
        if a_match:
            curr_id = a_match.group(1)
            is_parsing_note = False
        if curr_id in qs:
            if "【参考答案】" in text:
                ans_search = re.search(r'[A-D]', text.split("】")[-1])
                if ans_search: qs[curr_id]["ans"] = ans_search.group()
            elif "【实战解析】" in text:
                qs[curr_id]["note"] = text + "\n"
                is_parsing_note = True
            elif is_parsing_note and not re.match(r'^\d+[\.．\s]', text):
                qs[curr_id]["note"] += text + "\n"
    
    return [v for v in qs.values() if v["ans"]]

# --- 错题本持久化 ---
def save_errors(wrong_list):
    with open("my_errors.json", "w", encoding="utf-8") as f:
        json.dump(wrong_list, f, ensure_ascii=False)

def load_errors():
    if os.path.exists("my_errors.json"):
        with open("my_errors.json", "r", encoding="utf-8") as f:
            return json.load(f)
    return []

# --- 初始化 Session State ---
if 'index' not in st.session_state: st.session_state.index = 0
if 'wrong_pool' not in st.session_state: st.session_state.wrong_pool = load_errors()
if 'mode' not in st.session_state: st.session_state.mode = "全量练习"

# --- 界面 ---
st.title("🎓 逻辑判断智能刷题系统 V2.0")

with st.sidebar:
    st.header("⚙️ 控制面板")
    file_q = st.file_uploader("1. 上传本题篇", type="docx")
    file_a = st.file_uploader("2. 上传解析篇", type="docx")
    
    st.divider()
    
    st.session_state.mode = st.radio("选择模式", ["全量练习", "错题复习"])
    
    if st.button("🔥 清空所有错题记录"):
        if os.path.exists("my_errors.json"): os.remove("my_errors.json")
        st.session_state.wrong_pool = []
        st.rerun()

# --- 主逻辑 ---
if file_q and file_a:
    # 加载数据
    all_data = parse_docx(file_q, file_a)
    
    # 根据模式切换题库
    current_pool = all_data if st.session_state.mode == "全量练习" else st.session_state.wrong_pool
    
    if not current_pool:
        st.warning(f"当前【{st.session_state.mode}】模式下没有题目哦！")
    else:
        # 防止越界
        if st.session_state.index >= len(current_pool):
            st.session_state.index = 0
            
        item = current_pool[st.session_state.index]
        
        # 顶部信息栏
        col_info1, col_info2 = st.columns([3, 1])
        with col_info1:
            st.progress((st.session_state.index + 1) / len(current_pool))
        with col_info2:
            st.write(f"进度: {st.session_state.index + 1} / {len(current_pool)}")

        # 题目显示
        st.markdown(f"### 题目 {item['id']}")
        st.info(item['q'])
        
        # 答题区
        # 使用 key 绑定题目 ID，确保切换题目时选项重置
        user_choice = st.radio("请选择：", item['opts'], index=None, key=f"radio_{item['id']}_{st.session_state.index}")
        
        # 按钮区
        btn_col1, btn_col2, btn_col3, btn_col4 = st.columns([1,1,1,1])
        
        with btn_col1:
            if st.button("⬅️ 上一题") and st.session_state.index > 0:
                st.session_state.index -= 1
                st.rerun()
                
        with btn_col2:
            if st.button("🔎 提交/查看答案"):
                if user_choice:
                    user_letter = user_choice[0]
                    if user_letter == item['ans']:
                        st.success("✅ 答对了！")
                    else:
                        st.error(f"❌ 答错了，正确答案是：{item['ans']}")
                        st.markdown(f"**【解析】**\n{item['note']}")
                        # 记录错题
                        if not any(x['id'] == item['id'] for x in st.session_state.wrong_pool):
                            st.session_state.wrong_pool.append(item)
                            save_errors(st.session_state.wrong_pool)
                else:
                    st.warning("请先选一个选项")

        with btn_col3:
            if st.button("下一题 ➡️") and st.session_state.index < len(current_pool) - 1:
                st.session_state.index += 1
                st.rerun()

        with btn_col4:
            st.write(f"📊 错题本共: {len(st.session_state.wrong_pool)} 题")

else:
    st.info("💡 请在左侧上传 Word 文档开始刷题。程序会自动匹配题目与答案。")
