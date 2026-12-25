python3 -m http.server 8000
http://localhost:8000/

To update the writing page after adding a poem, run:

python3 updateScript.py

After adding or editing a blog post, run the same command to regenerate the
blog pages. For a post with media, put `entry.txt` in a folder under
`blog/entries/`; audio and image files can be placed in subfolders there.
Audio appears in a collapsed list with featured tracks below it. Images
appear in a collapsible gallery after the post.

Short stories can be added as `.docx` files under
`writing/shortStories/<year>/`. The filename becomes the story title, and
the script preserves paragraph indentation and basic text styling when it
generates the preview and full-story page.

Most of the content here is a work in progress, and often presented
            "unprofessionally" -- which is to say, a representation of my most
            authentic self. Even if it doesn't make me look great.

The cursor waits inside the line,<br>
                    a little door that has not learned my name.<br>
                    Outside, the morning gathers itself<br>
                    from pieces of weather and unfinished thought.
                </p>
                <p>
                    I bring one word to the doorway.<br>
                    It does not open.<br>
                    It becomes a window instead,<br>
                    and through it I can see<br>
                    the sentence waiting to be true.