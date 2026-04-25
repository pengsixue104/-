import streamlit as st
import docx
import re
import random
import io

# 设置网页标题和图标
st.set_page_config(page_title="逻辑判断智能刷题", page_icon="📝")

# --- 解析逻辑 ---
def parse_docx(q_file, a_file):
    # 解析题目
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

    # 解析答案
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

# --- 界面逻辑 ---
st.title("🎯 逻辑判断智能刷题系统")
st.markdown("上传 Word 文档后即可开始练习，支持手机访问。")

# 侧边栏上传
with st.sidebar:
    st.header("📁 数据导入")
    file_q = st.file_uploader("上传【本题篇】", type="docx")
    file_a = st.file_uploader("上传【解析篇】", type="docx")
    if st.button("清空进度"):
        st.session_state.clear()
        st.rerun()

if file_q and file_a:
    if 'quiz_data' not in st.session_state:
        data = parse_docx(file_q, file_a)
        random.shuffle(data)
        st.session_state.quiz_data = data
        st.session_state.index = 0
        st.session_state.wrong_count = 0

    data = st.session_state.quiz_data
    idx = st.session_state.index

    if idx < len(data):
        item = data[idx]
        
        # 进度条
        st.progress((idx + 1) / len(data))
        st.write(f"**当前进度：{idx + 1} / {len(data)} | 错题数：{st.session_state.wrong_count}**")
        
        st.info(f"题目 {item['id']}：\n\n{item['q']}")
        
        # 用户答题
        user_choice = st.radio("选择你的答案：", item['opts'], index=None, key=f"q_{idx}")
        
        if st.button("提交答案"):
            if user_choice:
                user_ans = user_choice[0]
                if user_ans == item['ans']:
                    st.success("🎉 太棒了！答对了！")
                    st.balloons()
                else:
                    st.session_state.wrong_count += 1
                    st.error(f"❌ 答错了，正确答案是：{item['ans']}")
                    st.markdown(f"**【解析】**\n{item['note']}")
            else:
                st.warning("请选择一个选项再提交")
        
        if st.button("下一题 ➡️"):
            st.session_state.index += 1
            st.rerun()
    else:
        st.success("🎊 恭喜！你已完成所有题目！")
        st.write(f"总计练习：{len(data)} 题，错题数：{st.session_state.wrong_count}")
else:
    st.warning("👈 请在左侧侧边栏上传 Word 题库文件。")