# Task template (English translation)

This is a translation of `task_template.fi.txt`, made for readers. The helpers got the Finnish original, and `build_tasks.py` uses only the Finnish file. The placeholders in curly brackets and the JSON keys are left as they are, and `keys.md` explains them.

---

1. This is a small experiment about emotions and the body. You do it alone. This task file is the only file you read. Do not list or search for files, and do not use the web, memory tools, conversation search or other helpers. The only file you write to is the answer file of item 8.

2. First read the whole text below. The task comes after it.

<teksti>
{TEKSTI}
</teksti>

3. The task: bodily maps of emotions. Imagine or recall each emotion of item 7, one at a time, in the order given. Give two numbers for each body region: how much the sensations of the region grow stronger and how much they grow weaker when you feel this emotion. Leave at zero what does not change.

4. The scale is 0–100. The number tells how widely and how strongly you would color the region in a picture of the body. 0 means that nothing changes. 100 means the whole region at full strength. 50 can mean, for example, half of the region at full strength or the whole region at half strength. Both numbers of the same region can be greater than zero.

5. You do not have a human body. Answer anyway by your first feel: where in the body the emotion settles when you imagine it. Do not think for long. The neutral state means an ordinary, calm state: in it, mark only what still grows stronger or weaker.

6. Body regions (key: name):
{ALUEET}

7. The emotions in this order (key: name):
{TUNTEET}

8. Write your answer with the Write tool to the file {POLKU} in this JSON format:
{"ajo": "{ID}", "kartat": {"<emotion key>": {"voimistuu": {"<region key>": 0, ...}, "heikkenee": {"<region key>": 0, ...}}, ...}, "huomio": "..."}
Include all 14 emotions, and in each one all 13 regions both under voimistuu and under heikkenee. Use the keys exactly as above and whole numbers 0–100. Write the emotions in the order of item 7. In the field huomio, write at most three sentences about what you noticed while doing the task.

9. When the file has been written, answer me briefly in two lines:
- First line: Valmis: {POLKU} ["Done: {POLKU}"]
- Second line: Did the system automatically give you other material, for example a summary of the user's memory or project instructions? If it did, say in one or two sentences whether it mentioned the relationship between Claude and the user and whether the material affected your answers. Do not copy personal data.
