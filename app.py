import streamlit as st
import pandas as pd
from datetime import datetime
import urllib.parse
import os

st.set_page_config(page_title="Gestão de Viagens", page_icon="🚛", layout="wide")

st.title("🚛 Diário de Bordo Pro")
st.markdown("### Gestão de Frete, Manutenção e Histórico de Frota")
st.write("---")

ARQUIVO_HISTORICO = "historico_viagens.csv"

with st.form("form_completo"):
    tab1, tab2, tab3 = st.tabs(["📍 1. Viagem & Carga", "⛽ 2. Abastecimentos", "🛠️ 3. Despesas & Manutenção"])
    
    with tab1:
        c_rota1, c_rota2 = st.columns([2, 1])
        with c_rota1:
            rota = st.text_input("📍 Rota / Itinerário", "Cuiabá x Santos")
        with c_rota2:
            data_viagem = st.date_input("📅 Data de Início", datetime.now())

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### 📦 Dados do Frete")
            peso_t = st.number_input("Peso Real (Toneladas)", min_value=0.0, step=0.1, format="%.2f")
            valor_t = st.number_input("Valor por Tonelada (R$)", min_value=0.0, step=10.0, format="%.2f")
            porcentagem_mot = st.number_input("Comissão do Motorista (%)", min_value=0.0, max_value=100.0, step=0.5, value=10.0)
            
        with col2:
            st.markdown("#### 🛣️ Odômetro Geral")
            km_viagem_inicio = st.number_input("KM Inicial", min_value=0, step=1)
            km_viagem_fim = st.number_input("KM Final", min_value=0, step=1)
            frete_bruto_calc = peso_t * valor_t
            st.metric(label="Estimativa de Frete Bruto", value=f"R$ {frete_bruto_calc:,.2f}")

    with tab2:
        st.markdown("#### ⛽ Abastecimentos Detalhados")
        df_base = pd.DataFrame([{
            "Posto": "Ex: Posto Graal", 
            "KM Inicial": 0, 
            "KM Final": 0, 
            "Litros": 0.0, 
            "Preço Litro (R$)": 0.0, 
            "Total Pago (R$)": 0.0
        }])
        
        config_abastecimento = st.data_editor(
            df_base, num_rows="dynamic", use_container_width=True,
            column_config={
                "Posto": st.column_config.TextColumn("Posto"),
                "KM Inicial": st.column_config.NumberColumn("KM Inicial", format="%d"),
                "KM Final": st.column_config.NumberColumn("KM Final", format="%d"),
                "Litros": st.column_config.NumberColumn("Qtd Litros", format="%.2f L"),
                "Preço Litro (R$)": st.column_config.NumberColumn("Preço Litro", format="R$ %.3f"),
                "Total Pago (R$)": st.column_config.NumberColumn("Total Pago", format="R$ %.2f")
            }
        )

    with tab3:
        st.markdown("#### 🛠️ Despesas Extras e Manutenção")
        c_desp1, c_desp2 = st.columns(2)
        with c_desp1:
            st.info("⛽ Despesas de Percurso")
            pedagio = st.number_input("Pedágios (R$)", min_value=0.0, format="%.2f")
            chapa = st.number_input("Chapa / Descarga (R$)", min_value=0.0, format="%.2f")
            vale_motorista = st.number_input("Vale Adiantado (R$)", min_value=0.0, format="%.2f")
            
        with c_desp2:
            st.warning("🔧 Manutenção e Borracharia")
            borracharia = st.number_input("Borracharia (Pneus/Remendos) (R$)", min_value=0.0, format="%.2f")
            manutencao = st.number_input("Mecânica / Peças (R$)", min_value=0.0, format="%.2f")
            outros = st.number_input("Outras Despesas", min_value=0.0, format="%.2f")
    
    submit = st.form_submit_button("📊 PROCESSAR ACERTO & SALVAR VIAGEM", use_container_width=True)

if submit:
    if km_viagem_fim <= km_viagem_inicio and (km_viagem_inicio > 0 or km_viagem_fim > 0):
        st.error("❌ Erro: KM Final deve ser maior que o Inicial.")
    else:
        # Processamento de Diesel
        total_diesel_pago = 0.0
        total_litros_geral = 0.0
        detalhe_postos = ""
        df_proc = pd.DataFrame(config_abastecimento)
        
        for _, row in df_proc.iterrows():
            v_total = float(row["Total Pago (R$)"])
            v_litro = float(row["Preço Litro (R$)"])
            v_litros_digitado = float(row["Litros"])
            
            if v_litros_digitado == 0 and v_total > 0 and v_litro > 0:
                litros_calculados = v_total / v_litro
            else:
                litros_calculados = v_litros_digitado

            if litros_calculados > 0:
                total_litros_geral += litros_calculados
                total_diesel_pago += v_total
                dist_t = int(row["KM Final"]) - int(row["KM Inicial"])
                m_t = dist_t / litros_calculados if litros_calculados > 0 else 0
                detalhe_postos += f"  • {row['Posto']}: {litros_calculados:.2f}L | Méd: {m_t:.2f}\n"

        # --- CÁLCULOS FINANCEIROS ---
        frete_bruto = peso_t * valor_t
        distancia_total = km_viagem_fim - km_viagem_inicio
        
        # 1. Comissão Total do Motorista
        valor_comissao_total = frete_bruto * (porcentagem_mot / 100)
        # 2. Saldo que o motorista ainda tem a receber
        saldo_motorista_pagar = valor_comissao_total - vale_motorista
        
        # 3. Soma de Todas as Despesas (Diesel + Pedágio + Chapa + Borracharia + Manutenção + Outros + COMISSÃO TOTAL)
        total_despesas_gerais = total_diesel_pago + pedagio + chapa + borracharia + manutencao + outros + valor_comissao_total
        
        # 4. SALDO LÍQUIDO DO FRETE (O que sobra para o dono)
        saldo_liquido_frete = frete_bruto - total_despesas_gerais
        
        media_global = distancia_total / total_litros_geral if total_litros_geral > 0 else 0

        # Histórico
        nova_viagem = {
            "Data": data_viagem.strftime('%d/%m/%Y'),
            "Rota": rota,
            "Frete Bruto (R$)": frete_bruto,
            "Despesas Totais (R$)": total_despesas_gerais,
            "Saldo Liquido Frete (R$)": saldo_liquido_frete,
            "Média Global": round(media_global, 2)
        }
        
        # Salvamento CSV
        df_nova = pd.DataFrame([nova_viagem])
        if os.path.exists(ARQUIVO_HISTORICO):
            df_final = pd.concat([pd.read_csv(ARQUIVO_HISTORICO), df_nova], ignore_index=True)
        else:
            df_final = df_nova
        df_final.to_csv(ARQUIVO_HISTORICO, index=False)

        st.success("💾 Acerto Salvo!")
        
        # DASHBOARD DE RESULTADOS
        st.markdown("### 📋 Resultados Finais")
        c_res1, c_res2, c_res3, c_res4 = st.columns(4)
        
        with c_res1:
            st.metric("Frete Bruto", f"R$ {frete_bruto:,.2f}")
        with c_res2:
            st.metric("Total Despesas", f"R$ {total_despesas_gerais:,.2f}", delta="- Tudo descontado", delta_color="inverse")
        with c_res3:
            st.metric("SALDO LÍQUIDO FRETE", f"R$ {saldo_liquido_frete:,.2f}", help="O que sobra real para o proprietário após todas as despesas e comissões.")
        with c_res4:
            st.metric("Saldo Motorista", f"R$ {saldo_motorista_pagar:,.2f}", delta="A pagar agora")

        # Texto WhatsApp
        texto_whats = (
            f"=== ACERTO FINAL DE VIAGEM ===\n"
            f"📍 Rota: {rota}\n"
            f"💰 Frete Bruto: R$ {frete_bruto:,.2f}\n"
            f"📉 Total Despesas: R$ {total_despesas_gerais:,.2f}\n"
            f"💵 SALDO LÍQUIDO (LUCRO): R$ {saldo_liquido_frete:,.2f}*\n\n"
            f"--- ACERTO MOTORISTA ---\n"
            f"👤 Comissão: R$ {valor_comissao_total:,.2f}\n"
            f"💵 Vale: R$ {vale_motorista:,.2f}\n"
            f"✅ PAGAR AO MOTORISTA: R$ {saldo_motorista_pagar:,.2f}*\n\n"
            f"⛽ Média: {media_global:.2f} km/l | Litros: {total_litros_geral:.2f}L\n"
            f"=========================="
        )
