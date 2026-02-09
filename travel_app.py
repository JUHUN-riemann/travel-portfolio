import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
from geopy.geocoders import Nominatim
import plotly.express as px
import json
import os
import hashlib
from datetime import datetime, timedelta

# --- 설정 ---
USER_DB_FILE = "users_db.json"
GEOJSON_URL = "https://raw.githubusercontent.com/python-visualization/folium/master/examples/data/world-countries.json"
ADMIN_PASSWORD = "Riemann6411791" 

# 국가 표준명 리스트
COUNTRY_LIST = sorted([
    "South Korea", "Japan", "China", "Vietnam", "Thailand", "Philippines", "Taiwan", "Hong Kong", "Singapore", "Malaysia", "Indonesia",
    "United States of America", "Canada", "Mexico", "Brazil", "Argentina", "Peru", "Chile",
    "United Kingdom", "France", "Germany", "Italy", "Spain", "Switzerland", "Netherlands", "Belgium", "Austria", "Czech Republic", "Hungary", "Portugal", "Greece", "Turkey", "Russia",
    "Australia", "New Zealand",
    "Egypt", "United Arab Emirates", "Saudi Arabia", "India", "Mongolia"
])

# 주요 도시 데이터베이스
CITY_DB = {
    "Japan": {"도쿄": "Tokyo", "오사카": "Osaka", "교토": "Kyoto", "후쿠오카": "Fukuoka", "삿포로": "Sapporo", "오키나와": "Okinawa", "나고야": "Nagoya"},
    "Vietnam": {"다낭": "Da Nang", "하노이": "Hanoi", "호치민": "Ho Chi Minh City", "나트랑": "Nha Trang", "푸꾸옥": "Phu Quoc"},
    "Thailand": {"방콕": "Bangkok", "치앙마이": "Chiang Mai", "푸켓": "Phuket", "파타야": "Pattaya"},
    "United States of America": {"뉴욕": "New York", "LA": "Los Angeles", "샌프란시스코": "San Francisco", "라스베가스": "Las Vegas", "하와이": "Hawaii", "시카고": "Chicago"},
    "France": {"파리": "Paris", "니스": "Nice", "마르세유": "Marseille", "리옹": "Lyon"},
    "United Kingdom": {"런던": "London", "맨체스터": "Manchester", "에든버러": "Edinburgh"},
    "Italy": {"로마": "Rome", "밀라노": "Milan", "베네치아": "Venice", "피렌체": "Florence", "나폴리": "Naples"},
    "Spain": {"바르셀로나": "Barcelona", "마드리드": "Madrid", "세비야": "Seville"},
    "China": {"베이징": "Beijing", "상하이": "Shanghai", "칭다오": "Qingdao"},
    "Taiwan": {"타이베이": "Taipei", "가오슝": "Kaohsiung"},
    "South Korea": {"서울": "Seoul", "부산": "Busan", "제주": "Jeju", "인천": "Incheon"}
}

st.set_page_config(page_title="Team Travel Portfolio", layout="wide", page_icon="✈️")

# --- 유틸리티 함수 ---
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def load_users():
    if os.path.exists(USER_DB_FILE):
        with open(USER_DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_users(users):
    with open(USER_DB_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=4)

def get_user_data_file(username):
    return f"travel_data_{username}.json"

def load_user_data(username):
    filename = get_user_data_file(username)
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_user_data(username, data):
    filename = get_user_data_file(username)
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def delete_user_data(username):
    filename = get_user_data_file(username)
    if os.path.exists(filename):
        os.remove(filename)

def get_lat_lon(city_name):
    geolocator = Nominatim(user_agent="travel_portfolio_v17")
    try:
        location = geolocator.geocode(city_name)
        if location: return location.latitude, location.longitude
    except: pass
    return None, None

# --- 세션 상태 초기화 ---
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'username' not in st.session_state:
    st.session_state.username = None
if 'trips' not in st.session_state:
    st.session_state.trips = []

# 입력 폼 리셋용
if 'form_cities_select' not in st.session_state: st.session_state.form_cities_select = []
if 'form_cities_text' not in st.session_state: st.session_state.form_cities_text = ""
if 'form_countries' not in st.session_state: st.session_state.form_countries = []
if 'form_cost' not in st.session_state: st.session_state.form_cost = 0
if 'form_memo' not in st.session_state: st.session_state.form_memo = ""

# ==========================================
# 1. 로그인 / 회원가입 / 프로필 관리
# ==========================================
if not st.session_state.logged_in:
    st.title("✈️ Team Travel Portfolio")
    tab_login, tab_signup, tab_manage = st.tabs(["🔑 로그인", "✨ 새 프로필 만들기", "⚙️ 프로필 관리"])
    
    users = load_users()
    
    with tab_login:
        st.subheader("본인의 프로필을 선택하세요")
        if not users:
            st.info("등록된 프로필이 없습니다.")
        else:
            selected_user = st.selectbox("이름 선택", list(users.keys()))
            password_input = st.text_input("비밀번호", type="password", key="login_pw")
            if st.button("로그인", type="primary"):
                if users[selected_user] == hash_password(password_input):
                    st.session_state.logged_in = True
                    st.session_state.username = selected_user
                    st.session_state.trips = load_user_data(selected_user)
                    st.rerun()
                else:
                    st.error("비밀번호가 틀렸습니다.")

    with tab_signup:
        st.subheader("새로운 여행 기록을 시작하세요")
        new_user = st.text_input("이름 (ID)")
        new_pw = st.text_input("비밀번호 설정", type="password", key="signup_pw")
        new_pw_confirm = st.text_input("비밀번호 확인", type="password", key="signup_pw2")
        if st.button("프로필 생성"):
            if new_user and new_pw:
                if new_user in users:
                    st.error("이미 존재하는 이름입니다.")
                elif new_pw != new_pw_confirm:
                    st.error("비밀번호 불일치")
                else:
                    users[new_user] = hash_password(new_pw)
                    save_users(users)
                    st.success("생성 완료! 로그인해주세요.")
                    st.rerun()

    with tab_manage:
        st.subheader("⚠️ 프로필 삭제")
        if users:
            target_user = st.selectbox("삭제할 프로필", list(users.keys()), key="del_user")
            auth_pw = st.text_input("비밀번호 (본인/관리자)", type="password", key="del_pw")
            if st.button("❌ 영구 삭제", type="primary"):
                input_hash = hash_password(auth_pw)
                if users[target_user] == input_hash or input_hash == hash_password(ADMIN_PASSWORD):
                    del users[target_user]
                    save_users(users)
                    delete_user_data(target_user)
                    st.success("삭제되었습니다.")
                    st.rerun()
                else:
                    st.error("비밀번호 불일치")

# ==========================================
# 2. 메인 앱
# ==========================================
else:
    with st.sidebar:
        st.title(f"👤 {st.session_state.username}")
        if st.button("로그아웃"):
            st.session_state.logged_in = False
            st.session_state.username = None
            st.rerun()
        
        st.divider()
        st.header("📂 데이터 관리")
        json_string = json.dumps(st.session_state.trips, indent=4, ensure_ascii=False)
        st.download_button("💾 백업 (다운로드)", json_string, f"travel_data_{st.session_state.username}.json", "application/json")
        
        uploaded_file = st.file_uploader("📂 복원 (업로드)", type=['json'])
        if uploaded_file and st.button("⚠️ 덮어쓰기"):
            try:
                loaded_data = json.load(uploaded_file)
                st.session_state.trips = loaded_data
                save_user_data(st.session_state.username, loaded_data)
                st.success("복원 완료!")
                st.rerun()
            except: st.error("파일 오류")

    st.title("✈️ My Global Travel Portfolio")
    tab1, tab2, tab3 = st.tabs(["🗺️ World Map & List", "📝 Add Trip", "🛂 Passport & Stats"])

    # --- Tab 1: 지도 ---
    with tab1:
        st.markdown("""
        <div style="background-color:#ffffff; padding:10px; border-radius:5px; border:1px solid #ddd; margin-bottom:10px; display:flex; gap:20px; align-items:center;">
            <div style="display:flex; align-items:center;">
                <span style="color:#3186cc; font-size:20px; margin-right:5px;">■</span>
                <span style="color:#000000; font-weight:bold;">Visited Country</span>
            </div>
            <div style="display:flex; align-items:center;">
                <span style="color:blue; font-size:20px; margin-right:5px;">●</span>
                <span style="color:#000000; font-weight:bold;">Visited City</span>
            </div>
            <div style="display:flex; align-items:center;">
                <span style="color:red; font-size:20px; margin-right:5px;">●</span>
                <span style="color:#000000; font-weight:bold;">Bucket List</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        m = folium.Map(location=[36.5, 127.5], zoom_start=3, min_zoom=2, max_bounds=True, tiles=None)
        folium.TileLayer("CartoDB positron", no_wrap=True).add_to(m)

        visited_countries = []
        for t in st.session_state.trips:
            if t['type'] == "Visited":
                if ',' in t['country']:
                    visited_countries.extend([c.strip() for c in t['country'].split(',')])
                else:
                    visited_countries.append(t['country'])
        
        if visited_countries:
            df_countries = pd.DataFrame({"Country": list(set(visited_countries)), "Value": 1})
            folium.Choropleth(
                geo_data=GEOJSON_URL,
                name="choropleth",
                data=df_countries,
                columns=["Country", "Value"],
                key_on="feature.properties.name",
                fill_color="YlGnBu",
                fill_opacity=0.6,
                line_opacity=0.2,
                nan_fill_opacity=0.0,
                legend_name="Visited Countries"
            ).add_to(m)

        grouped_trips = {}
        for trip in st.session_state.trips:
            if pd.isna(trip.get('lat')): continue
            city = trip['city']
            if city not in grouped_trips:
                grouped_trips[city] = {'lat': trip['lat'], 'lng': trip['lng'], 'visits': [], 'bucket': []}
            if trip['type'] == "Visited": grouped_trips[city]['visits'].append(trip)
            else: grouped_trips[city]['bucket'].append(trip)

        for city, data in grouped_trips.items():
            visit_count = len(data['visits'])
            is_visited = visit_count > 0
            
            color = "blue" if is_visited else "red"
            
            popup_content = f"<div style='min-width:150px'><h4>{city}</h4>"
            if is_visited:
                popup_content += f"<b>총 {visit_count}회 방문</b><br><hr>"
                for v in data['visits']:
                    start = v['start_date']
                    date_str = start[:7] if start else "날짜미상"
                    popup_content += f"📅 {date_str}<br>"
            else: popup_content += "<b>Bucket List</b><br>"
            popup_content += "</div>"

            folium.CircleMarker(
                location=[data['lat'], data['lng']],
                radius=5,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.9,
                popup=folium.Popup(popup_content, max_width=200),
                tooltip=f"{city}"
            ).add_to(m)

        st_folium(m, width="100%", height=500)

        st.subheader("📋 여행 기록 관리")
        
        if st.session_state.trips:
            df = pd.DataFrame(st.session_state.trips)
            df['start_date'] = pd.to_datetime(df['start_date'], errors='coerce')
            df['end_date'] = pd.to_datetime(df['end_date'], errors='coerce')
            
            visited_df = df[df['type'] == "Visited"].dropna(subset=['start_date', 'end_date'])
            if not visited_df.empty:
                unique_trips = visited_df.drop_duplicates(subset=['start_date', 'end_date'])
                total_trips_count = len(unique_trips)
                total_days_count = sum((row['end_date'] - row['start_date']).days + 1 for _, row in unique_trips.iterrows())
                st.metric(label="🌏 나의 해외여행 요약", value=f"{total_trips_count}회", delta=f"총 {total_days_count}일 체류")
            else:
                st.info("방문 기록이 없습니다.")

            st.info("행을 선택하고 키보드 'Delete' 키를 누르거나, 휴지통 아이콘을 클릭하면 삭제됩니다.")
            
            df = df.sort_values(by='start_date', ascending=False).reset_index(drop=True)
            
            edited_df = st.data_editor(
                df, num_rows="dynamic",
                column_config={
                    "lat": None, "lng": None,
                    "city": st.column_config.TextColumn("City", disabled=True),
                    "country": st.column_config.TextColumn("Country", disabled=True),
                    "cost": st.column_config.NumberColumn("비용", format="%d 원"),
                    "start_date": st.column_config.DateColumn("시작일"),
                    "end_date": st.column_config.DateColumn("종료일"),
                }, use_container_width=True
            )
            
            if st.button("변경사항 저장"):
                valid_rows = edited_df.dropna(subset=['city', 'country'])
                valid_rows['start_date'] = valid_rows['start_date'].apply(lambda x: x.strftime('%Y-%m-%d') if pd.notnull(x) else None)
                valid_rows['end_date'] = valid_rows['end_date'].apply(lambda x: x.strftime('%Y-%m-%d') if pd.notnull(x) else None)
                st.session_state.trips = valid_rows.to_dict(orient="records")
                save_user_data(st.session_state.username, st.session_state.trips)
                st.success("저장되었습니다!")
                st.rerun()

    # --- Tab 2: 여행지 추가 ---
    with tab2:
        st.markdown("### ✈️ 새로운 여행 추가")
        
        col1, col2 = st.columns(2)
        with col1:
            countries_input = st.multiselect("국가 선택", COUNTRY_LIST, key="input_countries", default=st.session_state.form_countries)
            
            available_cities = []
            for c in countries_input:
                if c in CITY_DB:
                    available_cities.extend(list(CITY_DB[c].keys()))
            
            selected_korean_cities = st.multiselect("도시 선택 (목록에 없으면 아래 직접 입력)", available_cities, key="select_cities", default=st.session_state.form_cities_select)
            manual_cities = st.text_input("도시 직접 입력 (쉼표로 구분, 영문 추천)", placeholder="ex) Paris, London", key="text_cities", value=st.session_state.form_cities_text)
            trip_type = st.radio("여행 타입", ["Visited", "Bucket List"], horizontal=True)
        
        with col2:
            if trip_type == "Visited":
                # [수정] 날짜 입력 범위 확장 (1970 ~ 현재+15년)
                min_date = datetime(1970, 1, 1).date()
                max_date = datetime(datetime.now().year + 15, 12, 31).date()
                
                dates = st.date_input("여행 기간", [], min_value=min_date, max_value=max_date)
                
                if len(dates) == 2:
                    st.info(f"🗓️ {(dates[1]-dates[0]).days}박 {(dates[1]-dates[0]).days+1}일")
                new_cost = st.number_input("총 경비 (전체 여행)", min_value=0, step=10000, format="%d", key="input_cost", value=st.session_state.form_cost)
            else:
                dates = []
                new_cost = 0
            new_memo = st.text_area("메모", placeholder="여행의 추억을 기록하세요.", key="input_memo", value=st.session_state.form_memo)

        if st.button("저장하기", type="primary"):
            final_city_list = []
            for k_city in selected_korean_cities:
                for country in countries_input:
                    if country in CITY_DB and k_city in CITY_DB[country]:
                        final_city_list.append(CITY_DB[country][k_city])
                        break
            if manual_cities:
                final_city_list.extend([c.strip() for c in manual_cities.split(',') if c.strip()])

            if not final_city_list:
                st.warning("도시를 선택하거나 입력해주세요.")
            else:
                country_str = ", ".join(countries_input) if countries_input else "Unknown"
                start_date, end_date = None, None
                if len(dates) == 2:
                    start_date, end_date = str(dates[0]), str(dates[1])
                elif len(dates) == 1:
                    start_date = end_date = str(dates[0])

                success_count = 0
                with st.spinner("위치 찾는 중..."):
                    for idx, city in enumerate(final_city_list):
                        lat, lng = get_lat_lon(city)
                        if lat:
                            current_cost = new_cost if idx == 0 else 0
                            new_trip = {
                                "city": city, "country": country_str, "type": trip_type,
                                "lat": lat, "lng": lng,
                                "start_date": start_date, "end_date": end_date,
                                "cost": current_cost, "memo": new_memo
                            }
                            st.session_state.trips.append(new_trip)
                            success_count += 1
                
                if success_count > 0:
                    save_user_data(st.session_state.username, st.session_state.trips)
                    st.success(f"{success_count}개 도시 저장 완료!")
                    st.session_state.form_cities_select = []
                    st.session_state.form_cities_text = ""
                    st.session_state.form_countries = []
                    st.session_state.form_cost = 0
                    st.session_state.form_memo = ""
                    st.rerun()
                else:
                    st.error("도시를 찾을 수 없습니다. 영문 철자를 확인해주세요.")

    # --- Tab 3: 여권 & 통계 ---
    with tab3:
        visited_trips = [t for t in st.session_state.trips if t['type'] == "Visited"]
        
        st.subheader("🛂 Digital Passport")
        if not visited_trips:
            st.info("방문 기록이 없습니다.")
        else:
            st.markdown("""
            <style>
            .passport-stamp {
                border: 3px double #d9534f; border-radius: 50%; color: #d9534f;
                padding: 10px; text-align: center; margin: 10px auto;
                width: 130px; height: 130px; display: flex; flex-direction: column;
                justify-content: center; align-items: center; transform: rotate(-12deg);
                box-shadow: 2px 2px 5px rgba(0,0,0,0.1); background-color: #fffaf0;
            }
            .passport-stamp h4 { margin: 0; font-size: 14px; font-weight: bold; }
            .passport-stamp p { margin: 0; font-size: 11px; }
            .passport-stamp .date { font-size: 10px; border-top: 1px solid #d9534f; margin-top: 5px; }
            </style>
            """, unsafe_allow_html=True)

            sorted_visited = sorted(
                visited_trips, 
                key=lambda x: x['start_date'] if x['start_date'] else "0000-00-00", 
                reverse=True
            )
            
            cols = st.columns(5)
            for i, trip in enumerate(sorted_visited):
                with cols[i % 5]:
                    date_str = trip['start_date'] if trip['start_date'] else "No Date"
                    country_display = trip['country'].split(',')[0] 
                    if len(country_display) > 10: country_display = country_display[:10] + ".."
                    
                    st.markdown(f"""
                    <div class="passport-stamp">
                        <h4>{country_display}</h4>
                        <p>{trip['city'][:12]}</p>
                        <div class="date">{date_str}</div>
                    </div>
                    """, unsafe_allow_html=True)

        st.divider()
        st.subheader("📊 Travel Statistics")
        if visited_trips:
            df = pd.DataFrame(visited_trips)
            df['start_date'] = pd.to_datetime(df['start_date'])
            
            st.markdown("##### 📈 나의 여행 성장 그래프")
            if df['start_date'].notnull().any():
                df_growth = df.sort_values('start_date')
                df_growth['cumulative_count'] = range(1, len(df_growth) + 1)
                fig_growth = px.line(df_growth, x='start_date', y='cumulative_count', markers=True, line_shape='hv')
                st.plotly_chart(fig_growth, use_container_width=True)

            col1, col2 = st.columns(2)
            with col1:
                st.markdown("##### 🏆 국가별 방문")
                all_countries = []
                for c in df['country']:
                    all_countries.extend([x.strip() for x in c.split(',')])
                
                country_counts = pd.Series(all_countries).value_counts().reset_index()
                country_counts.columns = ['country', 'count']
                fig_c = px.bar(country_counts, x='count', y='country', orientation='h', text='count')
                fig_c.update_layout(yaxis={'categoryorder':'total ascending'})
                st.plotly_chart(fig_c, use_container_width=True)
            
            with col2:
                st.markdown("##### 📅 연도별 여행")
                if df['start_date'].notnull().any():
                    df['year'] = df['start_date'].dt.year
                    unique_trips = df.drop_duplicates(subset=['start_date'])
                    year_counts = unique_trips['year'].value_counts().sort_index().reset_index()
                    year_counts.columns = ['year', 'count']
                    fig_y = px.bar(year_counts, x='year', y='count', text='count')
                    fig_y.update_xaxes(dtick=1)
                    st.plotly_chart(fig_y, use_container_width=True)
