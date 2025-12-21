import streamlit as st
import requests

API_BASE = "http://127.0.0.1:8000"

st.title("SEIA")
st.markdown("#### Este asistente puede ayudarte a analizar información de proyectos")

#Toggles section
with st.expander("Puedes consultar:"):
    st.write("""
    -Estado y avance de proyectos  
    -Fechas planificadas vs reales  
    -Costos y variaciones  
    -Indicadores de desempeño (CPI, SPI, CV)  
    -Proyectos por cliente  
    -Unidad de negocio o responsable  
    """)

with st.expander("Ejemplos de prompts:"):
    st.write("""
    -Resumen ejecutivo del proyecto GatesMRI_Implementación  
    -Estado de los proyectos que el Propietario es Diego Florez  
    -Escribe mejoras que aplicarias al proyecto PMIS_Procaps  
    -Duracion promedio de los proyectos  
    """)

with st.expander("Algunos Proyectos por consultar:"):
    st.write("""
    -PMIS_Ingredion_seguimiento  
    -PMIS_OwlCyberDefense_Implementación  
    -SOP_ACH_Soporte  
    -PMIS_CuerosVelez
""")

#Input form
with st.form("query_form"):
    user_question = st.text_area("Escribe tu pregunta:", height=150)
    submitted = st.form_submit_button("Consultar")

if submitted:
    if not user_question.strip():
        st.warning("Por favor, escribe una pregunta.")
    else:
        with st.spinner("Consultando modelo..."):
            try:
                # Make the POST request to the FastAPI backend
                response = requests.post(f"{API_BASE}/api/queryNatural", json={"question": user_question})
                result = response.json()

                if "response" in result:
                    # Streamlit can render Markdown directly
                    st.markdown("### 📄 Respuesta generada")
                    st.markdown(result["response"])

                    # Display parsed values for debugging
                    if "parsed" in result and result["parsed"]:
                        with st.expander("🔍 Ver valores parseados (Debug)"):
                            st.json(result["parsed"])
                else:
                    st.error(f"Error: {result.get('error', 'Respuesta inesperada')}")

                    # Show parsed values even on error for debugging
                    if "parsed" in result and result["parsed"]:
                        with st.expander("🔍 Ver valores parseados enviados (Debug)"):
                            st.json(result["parsed"])
            except Exception as e:
                st.error(f"No se pudo conectar con el backend: {e}")
