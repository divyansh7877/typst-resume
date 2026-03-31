// Resume Template Boilerplate
// Customize this template with your own styling

#let resume(
  name: "Your Name",
  contact: (
    email: "email@example.com",
    phone: "(555) 123-4567",
    location: "City, State",
    linkedin: "linkedin.com/in/username",
  ),
  summary: "Professional summary here",
  experience: (),
  education: (),
  skills: (),
) = {
  // Document setup
  set document(author: name, title: "Resume - " + name)
  set page(
    paper: "us-letter",
    margin: (top: 0.75in, bottom: 0.75in, left: 0.75in, right: 0.75in),
  )
  set text(font: "Linux Libertine", size: 10pt, fallback: true)

  // Name header
  align(center)[
    #text(size: 24pt, weight: "bold")[#name]
    #linebreak()
    #contact.email #h(1em) #contact.phone #h(1em) #contact.location
    #if contact.linkedin != "" [
      #h(1em) #contact.linkedin
    ]
  ]

  v(0.3em)

  // Summary
  if summary != "" [
    #heading(level: 1, outlined: false)[Summary]
    #summary
    #v(0.2em)
  ]

  // Experience
  if experience.len() > 0 [
    #heading(level: 1, outlined: false)[Experience]
    #for exp in experience [
      **#exp.title** #h(1fr) *#exp.dates* \
      #exp.company#if exp.location != "" [, #exp.location] \
      #if exp.description != "" [
        #exp.description
      ]
      #v(0.1em)
    ]
    #v(0.2em)
  ]

  // Education
  if education.len() > 0 [
    #heading(level: 1, outlined: false)[Education]
    #for edu in education [
      **#edu.degree]** #h(1fr) *#edu.dates* \
      #edu.institution#if edu.gpa != "" [, GPA: #edu.gpa] \
      #v(0.1em)
    ]
    #v(0.2em)
  ]

  // Skills
  if skills.len() > 0 [
    #heading(level: 1, outlined: false)[Skills]
    #for skill in skills [
      - #skill
    ]
  ]
}

// Default render
#resume()
