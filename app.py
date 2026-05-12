import streamlit as st
import pandas as pd

# =====================================
# PAGE SETTINGS
# =====================================

st.set_page_config(
    page_title="Stone Production Dashboard",
    layout="wide"
)

st.title("📱 Stone Production Dashboard")

# =====================================
# GOOGLE SHEETS DATA
# =====================================

sheet_id = "1Tp1qnTdzL7LvWcIe59bzm-rSWuN79I3nU-obReMyr_s"

base_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&sheet="

# =====================================
# READ SHEETS
# =====================================

@st.cache_data(ttl=60)

def load_data(sheet_name):

    return pd.read_csv(
        base_url + sheet_name
    )

inward = load_data("INWARD_DATA")

cutting = load_data("CUTTING_DATA")

polish = load_data("POLISH_DATA")

# =====================================
# CLEAN COLUMN NAMES
# =====================================

def clean_columns(df):

    df.columns = (
        df.columns
        .astype(str)
        .str.strip()
        .str.replace("\n", " ")
    )

    return df

inward = clean_columns(inward)

cutting = clean_columns(cutting)

polish = clean_columns(polish)

# =====================================
# STANDARDIZE COLUMN NAMES
# =====================================

def standardize_columns(df):

    rename_map = {}

    for col in df.columns:

        c = str(col).strip().upper()

        if "BLOCK" in c:
            rename_map[col] = "Block No"

        elif "PROCESS" in c:
            rename_map[col] = "Process"

        elif "SLAB" in c:
            rename_map[col] = "Slabs"

    df = df.rename(columns=rename_map)

    return df

inward = standardize_columns(inward)

cutting = standardize_columns(cutting)

polish = standardize_columns(polish)

# =====================================
# CLEAN BLOCK DATA
# =====================================

# =====================================
# CLEAN BLOCK DATA
# =====================================

def clean_block_data(df):

    df = df.copy()

    if "Block No" not in df.columns:

        st.error(f"Block No column missing: {df.columns.tolist()}")
        st.stop()

    df["Block No"] = (
        df["Block No"]
        .astype(str)
        .str.strip()
        .str.upper()
        .str.replace(" ", "")
        .str.replace(".0", "")
    )

    # REMOVE BLANKS
    df = df[
        df["Block No"].notna()
    ]

    df = df[
        df["Block No"]
        .astype(str)
        .str.strip()
        != ""
    ]

    # REMOVE INVALID ROWS
    df = df[
        ~df["Block No"].isin([
            "NAN",
            "0",
            "BLOCKNO"
        ])
    ]

    return df

inward = clean_block_data(inward)

cutting = clean_block_data(cutting)

polish = clean_block_data(polish)

# =====================================
# CREATE BASE BLOCK
# =====================================

def create_base_block(x):

    x = str(x).strip().upper()

    x = x.replace(" ", "")

    x = x.replace(".0", "")

    if x.endswith("A") or x.endswith("B"):

        return x[:-1]

    return x

inward["Base Block"] = inward["Block No"]

cutting["Base Block"] = cutting["Block No"].apply(
    create_base_block
)

polish["Base Block"] = polish["Block No"].apply(
    create_base_block
)

# =====================================
# PROCESS CLEANING
# =====================================

if "Process" in polish.columns:

    polish["Process"] = (
        polish["Process"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

# =====================================
# COUNTS
# =====================================

total_inward = inward[
    "Base Block"
].nunique()

total_cut = cutting[
    "Base Block"
].nunique()

if "Process" in polish.columns:

    polish_only = polish[
        polish["Process"] == "POLISH"
    ]

else:

    polish_only = polish.copy()

polished_blocks = polish_only[
    "Base Block"
].nunique()

pending_cutting = (
    total_inward - total_cut
)

pending_polish = (
    total_cut - polished_blocks
)

# =====================================
# DASHBOARD
# =====================================

st.subheader("📊 Production Summary")

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric(
    "Blocks Received",
    total_inward
)

col2.metric(
    "Blocks Cut",
    total_cut
)

col3.metric(
    "Pending Cutting",
    pending_cutting
)

col4.metric(
    "Blocks Polished",
    polished_blocks
)

col5.metric(
    "Pending Polish",
    pending_polish
)

st.divider()

# =====================================
# SMART BLOCK STATUS SEARCH
# =====================================

st.subheader("🔍 Smart Block Search")

search_block = st.text_input(
    "Enter Block Number"
)

if search_block:

    search = search_block.strip().upper()

    inward_found = inward[
        inward["Block No"]
        .str.contains(search, na=False)
    ]

    cutting_found = cutting[
        cutting["Block No"]
        .str.contains(search, na=False)
    ]

    polish_found = polish[
        polish["Block No"]
        .str.contains(search, na=False)
    ]

    inward_status = (
        "✅ Received"
        if not inward_found.empty
        else "❌ Not Received"
    )

    cutting_status = (
        "✅ Cut"
        if not cutting_found.empty
        else "❌ Pending"
    )

    grinding_status = (
        "✅ Grinding Done"
        if (
            "Process" in polish_found.columns
            and
            (
                polish_found["Process"]
                == "GRINDING"
            ).any()
        )
        else "❌ Pending"
    )

    polish_status = (
        "✅ Polished"
        if (
            "Process" in polish_found.columns
            and
            (
                polish_found["Process"]
                == "POLISH"
            ).any()
        )
        else "❌ Pending"
    )

    status_df = pd.DataFrame({

        "Process": [
            "Inward",
            "Cutting",
            "Grinding",
            "Polish"
        ],

        "Status": [
            inward_status,
            cutting_status,
            grinding_status,
            polish_status
        ]
    })

    st.dataframe(status_df)

    st.divider()

    st.write("### INWARD DATA")
    st.dataframe(inward_found)

    st.write("### CUTTING DATA")
    st.dataframe(cutting_found)

    st.write("### POLISH DATA")
    st.dataframe(polish_found)

st.divider()

# =====================================
# PENDING POLISH BLOCKS
# =====================================

st.subheader("🚨 Pending Polish Blocks")

cut_blocks = set(
    cutting["Base Block"]
)

polish_blocks = set(
    polish_only["Base Block"]
)

pending_blocks = (
    cut_blocks - polish_blocks
)

pending_display = pd.DataFrame({

    "Pending Blocks": sorted(
        list(pending_blocks)
    )
})

st.dataframe(pending_display)

st.divider()

# =====================================
# AI QUESTION BOX
# =====================================

st.subheader("🤖 Ask Factory Assistant")

question = st.text_input(
    "Ask a question about production"
)

q = (
    question
    .strip()
    .lower()
    if question
    else ""
)

# =====================================
# AI ANSWERS
# =====================================

if q:

    if "pending polish" in q:

        st.success(
            f"There are {pending_polish} blocks pending polish."
        )

    elif "blocks received" in q:

        st.success(
            f"Total blocks received are {total_inward}."
        )

    elif "blocks cut" in q:

        st.success(
            f"Total blocks cut are {total_cut}."
        )

    elif "blocks polished" in q:

        st.success(
            f"Total polished blocks are {polished_blocks}."
        )

    elif "status of" in q:

        try:

            block = (
                q.split("status of")[1]
                .strip()
                .upper()
            )

            inward_found = inward[
                inward["Block No"]
                .str.contains(block, na=False)
            ]

            cutting_found = cutting[
                cutting["Block No"]
                .str.contains(block, na=False)
            ]

            polish_found = polish[
                polish["Block No"]
                .str.contains(block, na=False)
            ]

            answer = f"""
            Block: {block}

            Inward:
            {"YES" if not inward_found.empty else "NO"}

            Cutting:
            {"YES" if not cutting_found.empty else "NO"}

            Polish:
            {"YES" if not polish_found.empty else "NO"}
            """

            st.success(answer)

        except:

            st.error(
                "Could not understand block number."
            )

    elif "slabs" in q:

        try:

            words = q.upper().split()

            block = None

            for word in words:

                if "SRS" in word:

                    block = word
                    break

            if block:

                if "Slabs" not in cutting.columns:

                    st.error(
                        "Slabs column not found."
                    )

                else:

                    slab_data = cutting[
                        cutting["Block No"]
                        .str.contains(block, na=False)
                    ]

                    if not slab_data.empty:

                        total_slabs = pd.to_numeric(
                            slab_data["Slabs"],
                            errors="coerce"
                        ).sum()

                        st.success(
                            f"Total slabs in {block} are {int(total_slabs)}."
                        )

                    else:

                        st.warning(
                            f"No slab data found for {block}."
                            )

            else:

                st.warning(
                    "Could not identify block number."
                )

        except Exception as e:

            st.error(f"Error: {e}")

    else:

        st.warning(
            "Question not understood yet."
        )
