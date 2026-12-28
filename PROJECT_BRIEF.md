# Project brief: portfolio and art gallery for Manahil Mohamed

## How you must work
- Build in the phases listed at the end. Do ONE phase, then stop, tell me how to test it, and wait for me to say "continue".
- Write complete, working files. No "TODO", no "rest of code here", no fake features.
- Run the project and fix errors before saying a phase is done. Say honestly what you could not test.
- Do not invent facts, dates, prices, employers, awards or testimonials. If something is missing, leave it empty and hide it.
- If something here is unclear, ask me before guessing.
- Look at the images in `reference/`. They are frames from two videos, read left to right, top to bottom. Match the style and movement, but do not copy their logos, text, artwork or code.

## Tech
- Django 5.2 LTS, Django templates, Django admin. SQLite for development, ready to switch to PostgreSQL.
- Three.js for the 3D gallery and intro cards, GSAP for animation, plain CSS. No React. Pin library versions.
- Pillow for images: resize and compress uploads automatically and keep the original.
- Secrets in `.env` (excluded from git). Include `requirements.txt` and a beginner-friendly README with Windows commands.

## Look and feel
- Deep near-black purple background (#0E0719), purple (#7C3AED), bright violet glow (#C084FC), soft white text (#F5F0FF).
- Frosted glass panels (backdrop blur, thin light border) and soft glows. Use glow on focus points, not everything.
- Elegant display font for headings, clean readable font for text.
- Slow, smooth, gallery-like motion that feels expensive. Never let motion make text hard to read.
- Works well on phones. Respect "reduce motion". Keyboard accessible with good contrast.

## Logo
Use `brand/logo.svg`, an "MM" monogram, as supplied. Do not redraw it. Use it in the header, footer, favicon and intro. Serve it as a static file. Admin may replace it with a PNG or WebP upload.

## Intro (match reference/intro-*.jpg), about 10 seconds
1. Dark screen. The logo tile (`brand/logo.svg`) fades in with a violet glow, then the white "MM" lines draw themselves (animate the stroke of the `.mark` paths).
2. The logo moves left and "Manahil Mohamed" types out beside it.
3. A "My work" title with a row of circular artwork thumbnails.
4. A "My skills" title with image cards drifting in depth.
5. The camera flies fast through a tunnel of artwork cards, with motion blur feel, then settles on one.
6. Pill buttons appear, then two short lines of large text (editable in admin).
7. The name and logo reveal, fading into the home page.
All images come from admin uploads. Show a "Skip" button from the start. Play once per visit, with a "Replay intro" link. No sound unless the visitor turns it on.

## Pages
- **Home:** name, short introduction, roles (Visual Artist, Art Facilitator, SEL Trainer), photo, selected work, "Hire me" button, "Visit my art gallery" button.
- **About:** profile, career objective, education, languages.
- **Experience:** animated timeline.
- **Hire me:** form (name, email, organisation, message) saved in admin and emailed to her, plus email and WhatsApp buttons. Add spam protection.
- **Art gallery:** separate page, also listed as part of her work experience.
- **Every main page, just before the footer:** "Skills" in a large rounded glass box, then "Tools" below it. Logos come from admin uploads and move in slow floating orbits, pausing and glowing on hover. A skill or tool with no logo shows its name.

## Art gallery (match reference/gallery-*.jpg)
- A real 3D hall: framed pictures on both walls, a warm-violet lamp above each, name and title underneath.
- Endless loop: the same pictures repeat seamlessly, with no visible jump, for any number of pictures from 3 to 100.
- Walk with scroll, drag, swipe or arrow keys. Moving the cursor turns the view slightly.
- Click a picture: the camera walks up to it. Click again: it opens a detail panel with a large image, title, description, category (painting, drawing, mural, digital), skills used, size, year, estimated price in KSh (show "Price on request" if empty), status (available, sold, not for sale) and an "I'm interested in this piece" button.
- That button opens a form with the piece already named. Save it in admin and email it to her. No online payment.
- Also provide a "List view", used automatically if 3D is not supported. Load textures lazily so it stays fast.

## Admin (she must never touch code)
Editable: profile and photo, logo, intro text and images, artworks (multiple images, order, show/hide, featured, show in intro), skills and tools with logos, experience, education, contact details with show/hide switches, and incoming messages. Use clear labels, image previews and help text.

## Content (load with a `seed` management command that is safe to run twice)
**Name:** Manahil Mohamed
**Location (public):** Kakuma, Kenya
**Email:** mohamedmanahil80@gmail.com
**Phone / WhatsApp:** +254 112 883 580

**Profile:** A creative and versatile Visual Artist, Art Facilitator and Social-Emotional Learning (SEL) Trainer with experience in youth development, creative education and inclusive learning. Passionate about using art, storytelling and participatory approaches to promote self-expression, build confidence and support personal growth. Skilled in graphic design, mural painting, photography, videography, transcription, data annotation, sales and lead generation, and digital content creation.

**Career objective:** To contribute my artistic, digital, facilitation and social-emotional learning skills to an organisation committed to creativity, youth empowerment, education and community development, combining art, digital technology and innovative learning approaches to empower communities and create meaningful positive social change.

**Experience** (leave all dates empty; I will add them in admin)
- SEL Facilitator, Voice for Equity: facilitated SEL activities that encouraged self-awareness, emotional expression, confidence, positive relationships and personal development among young people.
- Visual Art Trainer, Voice for Equity: facilitated visual arts and creative workshops in artistic expression, graphic design, mural painting and visual storytelling.
- Inclusive Education Volunteer, WeCanLead: supports inclusive learning and equal educational opportunities, encouraging participation of learners with diverse needs.
- Basic Computer Trainer: supported learners in basic computer skills and digital literacy.
- Volunteer Teacher, Alnur Primary: supported classroom teaching and pupil participation.
- Transcription and Data Annotation: converts recorded speech into text and reviews and labels information.
- Sales and Lead Generation: identifies potential customers and contributes to outreach.
- Graphic Design, Mural Painting, Photography and Videography: visual and multimedia content for communication and storytelling.

**Education and training:** KCSE; Advanced Computer Skills certificate; Somali Bantu Digital Inclusion Program; Humanity Hands; Entrepreneurship (Inkomoko); Visual Arts certificate. Keep each editable.

**Languages:** Arabic (native), English, Kiswahili

**Skills:** Drawing and Painting, Art Facilitation and Workshops, Social-Emotional Learning, Youth Mentorship, Graphic Design, Mural Painting, Photography, Videography, Visual Storytelling, Inclusive Learning, Transcription, Data Annotation, Sales and Lead Generation, Computer Skills, Communication and Collaboration

**Tools:** Canva, Figma (more added in admin)

**Referees:** show only "Available on request".

**Artworks** (files in `artwork/`; titles are drafts, prices empty)
| File | Draft title | Category | Skills |
|---|---|---|---|
| chains-and-voices.jpg | Chains and Voices | Painting | Painting, visual storytelling |
| elder.jpg | The Elder | Painting | Portraiture, painting |
| the-walk.jpg | The Walk | Painting | Composition, painting |
| breaking-through.jpg | Breaking Through | Painting | Figure painting, visual storytelling |
| two-sides.jpg | Two Sides | Painting | Portraiture, texture |
| portrait-in-pencil.jpg | Portrait in Pencil | Drawing | Pencil shading, portraiture |
| climate-mural.jpg | Plant a Tree | Mural (not for sale) | Mural painting, awareness messaging |

`artwork/profile-photo.jpg` is the photo for Home and About.

## Phases
1. Project setup, models, admin, seed command.
2. Home, About, Experience, Hire me, skills and tools section, theme.
3. 3D gallery, detail panel, interest form, list view.
4. Intro animation.
5. Phone testing, speed, accessibility, security check, deployment guide including permanent storage for uploaded images.

At the end of each phase, list what you built against this brief and what is still missing.
