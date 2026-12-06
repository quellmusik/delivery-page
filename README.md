# Delivery Page

A static client review page for Quell Content. Unzip the entire project and open
`clients/acme/site/index.html` in a browser to see the finished sample.

## Build a delivery

Use Python 3.12. From the project directory run:

    python -m pip install -r requirements.txt
    python build.py clients/acme

For another client, create a folder with a copy of the sample client.json and your
MP4 files. Edit client_name, project_name, delivery_date (YYYY-MM-DD), email
(the studio recipient), and the videos list. Replace studio@example.com before
sending a real delivery. Each video takes a title, filename, aspect_ratio
(such as 9:16 or 1:1), and notes (an empty string is allowed). Use MP4 filenames
relative to the client folder, under 50,000,000 bytes each. Use browser-playable
encodings such as H.264. The generator copies the media without transcoding.

Pass the new client folder to build.py. The site directory is generated output
and is replaced on each successful rebuild. Keep source media and edits outside
site. Open its index.html locally, or upload the complete contents of site to
your static host, keeping the HTML and MP4s together.

Approve and Request changes open a draft in the viewer's configured email
app with the client, project, video, decision and a blank Notes line. The viewer
can edit and send it. All styling is in templates/delivery.html.
