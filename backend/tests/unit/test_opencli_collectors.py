from app.collectors.opencli_collectors import (
    OpenCliSmzdmCollector,
    OpenCliWeiboCollector,
    OpenCliXiaohongshuCollector,
    OpenCliZhihuCollector,
)
from app.models.task import Task


class StubRunner:
    def __init__(self, payload):
        self.payload = payload

    def run_json(self, args, *, timeout=60):
        return self.payload


def test_xiaohongshu_command_builder() -> None:
    collector = OpenCliXiaohongshuCollector()
    assert collector.build_search_command("瑞幸咖啡", limit=5) == [
        "xiaohongshu",
        "search",
        "瑞幸咖啡",
        "--limit",
        "5",
        "-f",
        "json",
    ]


def test_other_collectors_command_builder() -> None:
    assert OpenCliWeiboCollector().build_search_command("咖啡", limit=10)[0] == "weibo"
    assert OpenCliZhihuCollector().build_search_command("咖啡", limit=10)[0] == "zhihu"
    assert OpenCliSmzdmCollector().build_search_command("咖啡", limit=10)[0] == "smzdm"


def test_xiaohongshu_collect_search_maps_to_common_shape() -> None:
    collector = OpenCliXiaohongshuCollector(
        runner=StubRunner(
            [
                {
                    "rank": 1,
                    "title": "瑞幸咖啡翻车了吗",
                    "author": "测试作者",
                    "likes": "123",
                    "url": "https://www.xiaohongshu.com/test",
                }
            ]
        )
    )
    task = Task(
        id="task_test",
        platform="xiaohongshu",
        keyword="瑞幸咖啡",
        query_params_json='{"limit":1}',
        status="pending",
        current_stage="queued",
        progress=0,
        retry_count=0,
        max_retries=2,
        error_category=None,
        error_code=None,
        error_message=None,
        collector_exit_code=None,
        cancel_requested=False,
        started_at=None,
        finished_at=None,
        created_at=None,
        updated_at=None,
    )
    result = collector.collect_search(task, limit=1)
    item = result.payload[0]
    assert item["title"] == "瑞幸咖啡翻车了吗"
    assert item["author_name"] == "测试作者"
    assert item["likes"] == 123
    assert item["evidence_level"] == "title_only"


def test_failure_classification_prefers_daemon() -> None:
    collector = OpenCliXiaohongshuCollector(runner=StubRunner([]))
    assert (
        collector._classify_command_failure("Error: Failed to start opencli daemon. Make sure port 19825 is available.")
        == "OPENCLI_DAEMON_START_TIMEOUT"
    )


def test_weibo_zhihu_smzdm_mapping_shapes() -> None:
    weibo = OpenCliWeiboCollector(
        runner=StubRunner(
            [{"rank": 1, "author": "作者甲", "time": "今天11:08", "title": "微博标题", "url": "https://weibo.com/x"}]
        )
    )
    zhihu = OpenCliZhihuCollector(
        runner=StubRunner(
            [{"rank": 1, "title": "知乎标题", "type": "pin_general", "author": "知乎作者", "votes": 0}]
        )
    )
    smzdm = OpenCliSmzdmCollector(
        runner=StubRunner(
            [{"rank": 1, "title": "值买标题", "mall": "天猫", "comments": 8, "price": "8.5元", "url": "//smzdm.com/x"}]
        )
    )

    task = Task(
        id="task_test",
        platform="weibo",
        keyword="咖啡",
        query_params_json='{"limit":1}',
        status="pending",
        current_stage="queued",
        progress=0,
        retry_count=0,
        max_retries=2,
        error_category=None,
        error_code=None,
        error_message=None,
        collector_exit_code=None,
        cancel_requested=False,
        started_at=None,
        finished_at=None,
        created_at=None,
        updated_at=None,
    )

    weibo_item = weibo.collect_search(task, limit=1).payload[0]
    assert weibo_item["publish_time"] == "今天11:08"
    assert weibo_item["url"] == "https://weibo.com/x"

    task.platform = "zhihu"
    zhihu_item = zhihu.collect_search(task, limit=1).payload[0]
    assert zhihu_item["likes"] == 0
    assert zhihu_item["url"] is None
    assert zhihu_item["extra_json"]["type"] == "pin_general"

    task.platform = "smzdm"
    smzdm_item = smzdm.collect_search(task, limit=1).payload[0]
    assert smzdm_item["author_name"] == "天猫"
    assert smzdm_item["comments"] == 8
    assert smzdm_item["url"] == "https://smzdm.com/x"
    assert smzdm_item["extra_json"]["price"] == "8.5元"
