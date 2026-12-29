FROM ros:jazzy-ros-base-noble
SHELL ["/bin/bash", "-eo", "pipefail", "-c"]

RUN apt-get -o Acquire::Retries=3 update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        build-essential cmake ca-certificates curl libasio-dev can-utils iproute2 \
        python3-colcon-common-extensions python3-pytest \
        ros-jazzy-rmw-cyclonedds-cpp ros-jazzy-tf2-geometry-msgs \
        ros-jazzy-xacro ros-jazzy-robot-state-publisher ros-jazzy-teleop-twist-keyboard \
    && rm -rf /var/lib/apt/lists/*

# Build the SDK against the container's toolchain, independent of the host ROS workspace.
ARG UGV_REV=f2704eacdc90357078cd93ec60aae08bb4baab35
RUN mkdir -p /tmp/ugv/src \
    && curl -fsSL --retry 3 "https://codeload.github.com/agilexrobotics/ugv_sdk/tar.gz/${UGV_REV}" -o /tmp/ugv/sdk.tgz \
    && echo "afc9b9e4454fe08dba3cef43164483979d8c46de0c306d8d1cf130c1bdb0de59  /tmp/ugv/sdk.tgz" | sha256sum -c - \
    && tar xzf /tmp/ugv/sdk.tgz --strip-components=1 -C /tmp/ugv/src \
    && cmake -S /tmp/ugv/src -B /tmp/ugv/build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF \
    && cmake --build /tmp/ugv/build --target ugv_sdk -j2 \
    && cmake --install /tmp/ugv/build \
    && install -Dm644 /tmp/ugv/src/LICENSE /usr/local/share/ugv_sdk/LICENSE \
    && rm -rf /tmp/ugv

ARG SCOUT_UID=1000
ARG SCOUT_GID=1000
RUN groupmod -n scout -g "$SCOUT_GID" ubuntu \
    && usermod -l scout -d /home/scout -m -u "$SCOUT_UID" -g scout ubuntu \
    && mkdir -p /home/scout/scout_ros2/{build,install,log} \
    && chown -R scout:scout /home/scout

ENV HOME=/home/scout ROS_DOMAIN_ID=1 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp \
    PYTHONDONTWRITEBYTECODE=1
WORKDIR /home/scout/scout_ros2
USER scout
COPY --chmod=755 entrypoint.sh /usr/local/bin/scout-entrypoint
ENTRYPOINT ["/usr/local/bin/scout-entrypoint"]
CMD ["bash"]
