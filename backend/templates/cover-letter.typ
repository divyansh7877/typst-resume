// Cover Letter Template Boilerplate
// Customize this template with your own styling

#let cover-letter(
  name: "Your Name",
  address: "123 Your Street\nCity, State 12345",
  email: "email@example.com",
  phone: "(555) 123-4567",
  date: "March 2026",
  recipient: (
    name: "Hiring Manager",
    company: "Company Name",
    address: "456 Business Ave\nCity, State 67890",
  ),
  subject: "Application for [Position Title]",
  greeting: "Dear Hiring Manager,",
  body: (),
  closing: "Sincerely",
) = {
  // Document setup
  set document(author: name, title: "Cover Letter - " + name)
  set page(
    paper: "us-letter",
    margin: (top: 1in, bottom: 1in, left: 1in, right: 1in),
  )
  set text(font: "Linux Libertine", size: 11pt, fallback: true)

  // Sender info
  if name != "" [
    #text(weight: "bold")[#name]
    #linebreak()
  ]
  if address != "" [#address #linebreak()]
  if email != "" [#email #linebreak()]
  if phone != "" [#phone #linebreak()]

  v(0.5em)

  // Date
  #date
  v(0.5em)

  // Recipient
  if recipient.name != "" [
    #recipient.name
    #linebreak()
  ]
  if recipient.company != "" [
    #recipient.company
    #linebreak()
  ]
  if recipient.address != "" [#recipient.address]

  v(0.5em)

  // Subject
  if subject != "" [
    **Re: #subject**
    #v(0.5em)
  ]

  // Greeting
  #greeting
  v(0.3em)

  // Body paragraphs
  #for para in body [
    #para
    #v(0.3em)
  ]

  // Closing
  #closing,
  v(1em)

  #name
}

// Default render
#cover-letter()
