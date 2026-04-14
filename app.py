import streamlit as st
import pandas as pd
import pydeck as pdk
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

# Configuração de estilo "Clean/Old Money"
st.set_page_config(page_title="Jumbo Analytics - Mapa de Calor", layout="wide")

st.title("📍 Mapeamento Geográfico de Clientes")
st.markdown("Suba sua planilha de vendas para visualizar a densidade por região.")

# 1. Upload do Arquivo
uploaded_file = st.file_uploader("Escolha sua planilha (CSV ou Excel)", type=['csv', 'xlsx'])

if uploaded_file:
    # Carregar dados
    if uploaded_file.name.endswith('.csv'):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)

    if 'CEP' in df.columns:
        st.success(f"Planilha carregada! Encontramos {len(df)} registros.")
        
        # 2. Geocodificação (Transformar CEP em Coordenadas)
        # Nota: Em produção com milhares de CEPs, o ideal é ter isso já no BigQuery.
        geolocator = Nominatim(user_agent="jumbo_analytics")
        geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1)

        with st.spinner("Localizando CEPs no mapa... Isso pode demorar um pouco."):
            # Para o teste ser rápido, vamos pegar apenas os 10 primeiros ou CEPs únicos
            df_mapa = df.drop_duplicates(subset=['CEP']).head(20).copy()
            
            # Adicionamos "Brasil" ao CEP para ajudar a API a não se perder
            df_mapa['location'] = df_mapa['CEP'].apply(lambda x: geolocator.geocode(f"{x}, Brazil"))
            df_mapa['lat'] = df_mapa['location'].apply(lambda loc: loc.latitude if loc else None)
            df_mapa['lon'] = df_mapa['location'].apply(lambda loc: loc.longitude if loc else None)
            
            # Limpar CEPs não encontrados
            df_mapa = df_mapa.dropna(subset=['lat', 'lon'])

        # 3. Visualização com Pydeck (O visual premium)
        st.subheader("Visualização 3D de Volume")
        
        view_state = pdk.ViewState(
            latitude=df_mapa['lat'].mean(),
            longitude=df_mapa['lon'].mean(),
            zoom=4,
            pitch=45
        )

        layer = pdk.Layer(
            'HeatmapLayer', # Mapa de calor para ver "manchas" de vendas
            data=df_mapa,
            get_position='[lon, lat]',
            radius_pixels=60,
        )

        st.pydeck_chart(pdk.Deck(
            initial_view_state=view_state,
            layers=[layer],
            map_style='mapbox://styles/mapbox/light-v9' # Estilo clean
        ))
        
        st.dataframe(df_mapa[['CEP', 'lat', 'lon']])

    else:
        st.error("A planilha precisa ter uma coluna chamada 'CEP'.")
