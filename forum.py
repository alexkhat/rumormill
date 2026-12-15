# RumorMill - the forum: shared posts every trader can read before deciding


def add_post(forum, day, author, text):
    """Add one post to the forum."""
    forum.append({"day": day, "author": author, "text": text})


def recent_posts(forum, limit=5):
    """The newest posts, at most `limit` of them."""
    return forum[-limit:]


def format_posts(posts):
    """Turn posts into readable text for the AI prompt (and the screen)."""
    if not posts:
        return "The forum is empty."
    lines = []
    for post in posts:
        lines.append(f"- Day {post['day']}, {post['author']}: {post['text']}")
    return "\n".join(lines)