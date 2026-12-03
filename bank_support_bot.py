
import streamlit as st
import pandas as pd
from groq import Groq

st.title("🏦Bank Support Bot - Banking Assistant")

# Groq API key
key = st.sidebar.text_input(
    "Enter your Groq key",
    type="password"
)

# Load customer data
customer = pd.read_csv("customers.csv")

# Load employee availability
employees = pd.read_csv("employees.csv")

# Session state for bookings
if "bookings" not in st.session_state:
    st.session_state.bookings = []

# Rule-based prompting
rule = """
You are BankBot, an assistant for a bank.

Rules:
1. Only answer questions about accounts, cards,
   loans, balances and transactions.
2. Only provide information belonging to the
   customer identified by their name.
3. Never share another customer's information.
4. Never reveal full account numbers, OTPs or passwords.
5. If the customer asks anything outside banking,
   say:
   "I can only help with bank questions and
   booking appointments."
6. If the customer needs personal assistance,
   suggest booking a callback with an available
   bank employee.
7. Do not invent banking information.
"""

# Customer chatbot
st.subheader("Chat with BankBot")

name = st.selectbox(
    "Select your name",
    customer["Name"].tolist()
)

question = st.text_input("Ask your banking question")

if st.button("Send"):
    if not key:
        st.warning("Please enter your Groq API key.")
    elif question.strip() == "":
        st.warning("Please enter a question.")
    else:
        # Get selected customer's data only
        user_data = customer[
            customer["Name"] == name
        ].iloc[0].to_dict()

        client = Groq(api_key=key)

        try:
            response = client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=[
                    {
                        "role": "system",
                        "content": rule
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Customer name: {name}\n"
                            f"Customer banking information: "
                            f"{user_data}\n"
                            f"Question: {question}"
                        )
                    }
                ]
            )

            st.write(
                response.choices[0].message.content
            )

        except Exception as e:
            st.error(f"Error: {e}")


# Callback booking section
st.divider()

st.subheader("📞Book a callback with a bank officer")

reasons = [
    "Loan enquiry",
    "Card blocked/lost",
    "Account opening",
    "Failed transaction",
    "Fixed deposit",
    "Net banking help",
    "Complaint",
    "Other"
]

# Find available employees
free_employees = employees[
    employees["Available"].astype(str).str.strip().str.lower()
    == "yes"
]

# Create available time slots
slots = [
    f"{row['Officer']} ({row['Department']}) - "
    f"{row['Day']} {row['Time']}"
    for _, row in free_employees.iterrows()
]

# Booking form
with st.form("booking_form"):

    booking_name = st.selectbox(
        "Your name",
        customer["Name"].tolist()
    )

    reason = st.selectbox(
        "Reason for callback",
        reasons
    )

    if slots:
        slot = st.selectbox(
            "Pick an available officer slot",
            slots
        )
    else:
        slot = None
        st.warning("No available officer slots.")

    submit = st.form_submit_button(
        "Book callback",
        disabled=not slots
    )

if submit and slot:

    phone = customer.loc[
        customer["Name"] == booking_name,
        "Phone"
    ].iloc[0]

    st.session_state.bookings.append({
        "Name": booking_name,
        "Phone": phone,
        "Reason": reason,
        "Officer slot": slot,
        "Status": "Requested"
    })

    st.success(
        f"Callback requested for {booking_name} "
        f"about {reason} with {slot}."
    )


# Employee availability table
with st.expander("View officer availability"):
    st.dataframe(
        employees,
        hide_index=True
    )


# Bank staff booking dashboard
if st.session_state.bookings:

    st.subheader("Callback requests (Bank Staff View)")

    st.dataframe(
        pd.DataFrame(st.session_state.bookings),
        hide_index=True
    )
