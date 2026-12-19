import pandas as pd
import streamlit as st
import data_base as db

st.title("📚 Library System")

tab_books, tab_members, tab_borrow, tab_loans = st.tabs(
    ["Books", "Members", "Borrow", "Active loans"]
)

with tab_books:
    st.subheader("Add a book")
    with st.form("add_book", clear_on_submit=True):
        title = st.text_input("Title")
        author = st.text_input("Author")
        copies = st.number_input("Copies", min_value=1, value=1)
        if st.form_submit_button("Add book"):
            if title and author:
                db.add_book(title, author, copies)
                st.success("Book added.")
            else:
                st.error("Title and author are required.")

    st.subheader("All books")
    books = db.get_books()
    if books:
        st.dataframe(pd.DataFrame(books), hide_index=True)
    else:
        st.info("No books yet.")

with tab_members:
    st.subheader("Add a member")
    with st.form("add_member", clear_on_submit=True):
        name = st.text_input("Name")
        email = st.text_input("Email")
        phone = st.text_input("Phone number")
        social_number = st.text_input("Social number")
        if st.form_submit_button("Add member"):
            if name and email and phone and social_number:
                ok, message = db.add_member(name, email, phone, social_number)
                if ok:
                    st.success(message)
                else:
                    st.error(message)
            else:
                st.error("All fields are required.")

    st.subheader("All members")
    members = db.get_members()
    if members:
        st.dataframe(pd.DataFrame(members), hide_index=True)

        st.subheader("Member history")
        chosen = st.selectbox(
            "Pick a member",
            members,
            format_func=lambda m: m["name"],
            key="history_member",
        )
        history = db.get_member_history(chosen["id"])
        if history:
            st.dataframe(pd.DataFrame(history), hide_index=True)
        else:
            st.info("No loans yet.")
    else:
        st.info("No members yet.")

with tab_borrow:
    st.subheader("Borrow a book")
    books = db.get_books()
    members = db.get_members()
    available_books = [b for b in books if b["available"] > 0]

    if not members or not available_books:
        st.info("You need at least one member and one available book.")
    else:
        member = st.selectbox("Member", members, format_func=lambda m: m["name"])
        book = st.selectbox(
            "Book",
            available_books,
            format_func=lambda b: f"{b['title']} ({b['available']} available)",
        )
        if st.button("Borrow"):
            ok, message = db.borrow_book(book["id"], member["id"])
            if ok:
                st.success(message)
            else:
                st.error(message)

with tab_loans:
    st.subheader("Who has which book right now")
    loans = db.get_active_loans()
    if not loans:
        st.info("No active loans.")
    else:
        overdue_count = sum(l["overdue"] for l in loans)
        if overdue_count:
            st.warning(f"{overdue_count} overdue loan(s)")

        for loan in loans:
            col1, col2 = st.columns([4, 1])
            status = "🔴 OVERDUE" if loan["overdue"] else "🟢"
            col1.write(
                f"{status} **{loan['book']}** → {loan['member']} "
                f"(due {loan['due_on']})"
            )
            if col2.button("Return", key=f"return_{loan['loan_id']}"):
                db.return_book(loan["loan_id"])
                st.rerun()